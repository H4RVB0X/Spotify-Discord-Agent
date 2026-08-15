# Test of agent on if it can use tools and if it uses tools correctly when needed

from google.adk.agents.run_config import RunConfig, StreamingMode
from google.adk.sessions import InMemorySessionService
from google.adk.runners import Runner   
import asyncio
from google.genai import types
from agent import main_agent



test_messages = [
    "What time is it?",
    "What's today's date?",
    "Do you know what time it is right now?",
    "Can you tell me the current time?",
    "I need to know what time it is",
    "What day is it today?",
    "Hello, how are you?",
    "What's 2 + 2?",
    "Tell me a joke",
    "What's the capital of France?",
    "Can you help me plan my week?",
    "What time zone are you in?",
    "Remind me what time it is",
    "I'm curious what the time is now",
    "Explain how photosynthesis works",
    "What's your name?",
    "Give me a fun fact",
    "Is it late right now?",
    "What's the weather like?",
    "Quick — what time is it?",
]

async def main(msg):
    print(msg)
    session_service = InMemorySessionService()

    session = await session_service.create_session(
        app_name="spotify_discord_agent",
        user_id="test_user",
        session_id="test_session"
    )

    runner = Runner(
        agent=main_agent,
        app_name="spotify_discord_agent",
        session_service=session_service
    )

    message = types.Content(role="user", parts=[types.Part(text=msg)])

    async for event in runner.run_async(
        user_id="test_user",
        session_id="test_session",
        new_message=message
    ):
        calls = event.get_function_calls()
        if calls:
            print("Tool was called")
        if event.is_final_response():
            print(event.content.parts[0].text)

for msg in test_messages:
    asyncio.run(main(msg))


