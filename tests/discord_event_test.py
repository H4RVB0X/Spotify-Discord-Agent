import discord
import os

intents = discord.Intents.default()
intents.message_content = True  # matches the privileged intent you enabled

client = discord.Client(intents=intents)

@client.event
async def on_ready():
    print(f"Logged in as {client.user}")

@client.event
async def on_message(message):
    if message.author == client.user:
        return  # stops the bot replying to itself in an infinite loop

    if client.user in message.mentions:
        await message.channel.send("hello")

client.run(os.environ["DISCORD_TOKEN"])