import config
import discord

_client = None

def set_client(client):
    global  _client
    _client = client

async def send_announcement(message :str) -> str:
    """
    Used to send a message to the announcements channel.
    """
    channel = _client.get_channel(int(config.get_env("ANNOUNCEMENTS_CHANNEL_ID")))
    if channel is None:
        return "Error: announcements channel not found"
    else:
        await channel.send(message)
        return "Announcement sent successfully."
