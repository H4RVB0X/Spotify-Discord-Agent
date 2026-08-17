import datetime
import config
from zoneinfo import ZoneInfo
from google.adk.agents import LlmAgent
from tools.discord_tools import send_announcement
from tools.pushover_tools import send_pushover_notification
from tools.memory_tools import (
    plays_on, 
    search_plays, 
    top_artists, 
    top_tracks,
    total_listening_time, 
    listening_by_hour, 
    listening_by_day
)

from tools.spotify_tools import (
    currently_playing,
    recently_played,
    skip_track,
    previous_track,
    set_volume
)


def get_current_time() -> str:
    """
    Returns the current time.
    It should be used if the date or time is required.
    """
    now = datetime.datetime.now(ZoneInfo("Europe/London"))
    report = (
        f'The current time is {now.strftime("%Y-%m-%d %H:%M:%S")}'
    )
    return(report)

main_agent = LlmAgent(
    model = config.get_model_backend(),
    name = "assistant_agent",
    instruction= "You are a helpful assistant, answer questions and use tools when appropriate",
    tools = [
        get_current_time,
        send_announcement,
        send_pushover_notification,
        currently_playing,
        recently_played,
        skip_track,
        previous_track,
        set_volume,
        plays_on,
        search_plays,
        top_artists,
        top_tracks,
        total_listening_time,
        listening_by_hour, 
        listening_by_day
    ]
)
# Main agent definition to be called when needed. Tools are also defined and connected to the agent
