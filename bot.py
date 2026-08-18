import discord
import config
import tools.discord_tools as discord_tools
import json
import datetime
import asyncio
import signal
from agent import main_agent
from health import run_health_server
from listener_poller import run_poller
from budget import check_cooldown, is_allowed, record_usage
from google.adk.agents.run_config import RunConfig
from google.adk.agents.invocation_context import LlmCallsLimitExceededError
from google.adk.sessions import InMemorySessionService
from google.adk.runners import Runner
from google.genai import types

async def get_or_create_session(session_service,app_name,user_id,session_id):
    # Checks if the session already exists or not and if not creates a new session
    session = await session_service.get_session(
        app_name=app_name,
        user_id=user_id,
        session_id=session_id
    )
    if not session:
        session = await session_service.create_session(
            app_name=app_name,
            user_id=user_id,
            session_id=session_id
        )
    return session

def chunk_message(text, limit = 2000):
    # splits the message into 2000 character chunks due to discords limit. Splits at a space so words arent cut off
    chunks = []
    start = 0
    while start < len(text):
        end = start + limit
        if end >= len(text):
            piece = text[start:]
            start = len(text)
        else:
            last_space = text.rfind(" ", start, end)
            if last_space == -1:
                piece = text[start:end]
                start = end
            else:
                end = last_space
                piece = text[start:end]
                start=end + 1
        chunks.append(piece)
    return chunks

intents = discord.Intents.default()
intents.message_content = True

client = discord.Client(intents=intents)

discord_tools.set_client(client)

session_service = InMemorySessionService()
runner = Runner(
    agent=main_agent,
    app_name=config.APP_NAME,
    session_service=session_service
)
allowed_user_ids = config.get_allowed_ids("ALLOWED_USER_IDS")
allowed_channel_ids = config.get_allowed_ids("ALLOWED_CHANNEL_IDS")
run_config = RunConfig(max_llm_calls=25)

@client.event
async def on_ready():
    print(f"Logged in as {client.user}")

@client.event
async def on_message(message):
    if message.author.bot:
        # Check if the message is by itself to stop infinite loops
        return 
    
    if message.author.id not in allowed_user_ids:
        # Checks if the message is by an allowed user
        return  

    if message.channel.id not in allowed_channel_ids:
        # Checks if the channel is allowed in the .env
        return
    
    user_id = str(message.author.id) # user id is set to the person who messaged the bot

    if not check_cooldown(user_id):
        # Checks if it has been 3 seconds before the last message
        await message.channel.send("Give me a moment to catch up — try again in a few seconds.")
        return
    
    if not is_allowed():
        # Checks if the daily token limit has been reached
        await message.channel.send("Daily usage limit reached — try again tomorrow.")
        return
    
    async with message.channel.typing():
        session = await get_or_create_session(session_service, config.APP_NAME, user_id, user_id) # session is made or fetched
        wrapped_message = types.Content(role="user", parts=[types.Part(text=message.content)])# message sent to the agent is created
        final_text = None
        try:
            async for event in runner.run_async( # message is sent to the agent
                user_id=user_id,
                session_id=user_id,
                new_message=wrapped_message,
                run_config=run_config
            ):
                if event.is_final_response(): # when it is the agent's final response it saved to final_text
                    final_text = event.content.parts[0].text
                if event.usage_metadata:
                    record_usage(event.usage_metadata.total_token_count)
                    log_entry = {
                        "event": "llm_call",
                        "user_id": user_id,
                        "model": config.get_env("GEMINI_MODEL"),
                        "prompt_tokens": event.usage_metadata.prompt_token_count,
                        "response_tokens": event.usage_metadata.candidates_token_count,
                        "total_tokens": event.usage_metadata.total_token_count,
                        "timestamp": datetime.datetime.now().isoformat()
                    }
                    print(json.dumps(log_entry))
        except LlmCallsLimitExceededError:
            final_text = "Sorry, that took too many steps to process — please try rephrasing or ask something simpler."
        if final_text:
            for chunk in chunk_message(final_text):
                await message.channel.send(chunk)
        else:
            await message.channel.send("Unable to generate a response please try again")

async def main():
    # get a reference to the currently running event loop
    loop = asyncio.get_running_loop()

    health_task = asyncio.create_task(run_health_server())
    discord_task = asyncio.create_task(client.start(config.get_env("DISCORD_TOKEN")))
    poller_task = asyncio.create_task(run_poller())

    def handle_shutdown(): # what happens when SIGTERM arrives
        print("SIGTERM recieved, shutting down")
        asyncio.create_task(client.close())
        health_task.cancel()
        poller_task.cancel()

    loop.add_signal_handler(signal.SIGTERM, handle_shutdown) # register the function to run when SIGTERM is recieved

    await asyncio.gather(
        discord_task,
        health_task,
        poller_task,
        return_exceptions=True
    )

discord.utils.setup_logging()

if __name__ == "__main__":
    asyncio.run(main())