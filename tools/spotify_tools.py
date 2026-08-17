import spotipy
import config
from spotipy.cache_handler import MemoryCacheHandler
from spotipy.oauth2 import SpotifyOAuth
from spotipy.exceptions import SpotifyException

scope = "user-read-currently-playing user-read-recently-played user-read-playback-state user-modify-playback-state"

token_info = {
    "access_token": "",
    "token_type": "Bearer",
    "expires_in": 3600,
    "scope": scope,
    "expires_at": 0,
    "refresh_token": config.get_env("SPOTIFY_REFRESH_TOKEN")
}

cache_handler = MemoryCacheHandler(token_info=token_info)

sp = spotipy.Spotify(auth_manager=SpotifyOAuth(
    client_id=config.get_env("SPOTIFY_CLIENT_ID"),
    client_secret=config.get_env("SPOTIFY_CLIENT_SECRET"),
    redirect_uri="http://127.0.0.1:5000/callback",
    scope=scope,
    cache_handler=cache_handler
))

def currently_playing() ->str:
    """
    Used to fetch what song is currently being played on spotify by the user
    """
    result = sp.current_user_playing_track()

    if result is None or not result['is_playing']:
        return "Nothing is currently playing."
    track_name = result['item']['name']
    artist_name = result['item']['artists'][0]['name']

    return f"Currently playing: {track_name} by {artist_name}"

def _get_recently_played_raw(limit=10):
    """Internal helper — not a tool. Returns raw API response."""
    return sp.current_user_recently_played(limit=limit)


def recently_played(limit: int = 10) ->str:
    """
    Used to fetch what songs were recently being played on spotify by the user
    Can only fetch between the last 1 and 25 songs
    """

    if limit < 1 or limit > 25:
        limit = 10

    result = _get_recently_played_raw(limit=limit)

    if not result['items']:
        return "No recently played tracks found."

    lines = []

    for item in result["items"]:
        track_name = item['track']['name']
        artist_name = item['track']['artists'][0]['name']
        lines.append(f"{track_name} by {artist_name}")

    return "\n".join(lines)

def skip_track() ->str:
    """
    Used to skip user's playback to the next track.
    """
    try:
        sp.next_track()
        return "Skipped to next track."
    except SpotifyException as e:
        return f"Couldn't skip track: {e}"

def previous_track() ->str:
    """
    Used to skip user's playback to the previous track.
    """
    try:
        sp.previous_track()
        return "Skipped to previous track."
    except SpotifyException as e:
        return f"Couldn't skip to previous track: {e}"

def set_volume(volume_percent:int) ->str:
    """
    Used to set the user's volume percentage from 0-100%
    Only integer value's between 0 and 100 can be used
    """

    if volume_percent < 0 or volume_percent > 100:
        return "Volume must be between 0 and 100."

    try:
        sp.volume(volume_percent)
        return f"Volume set to {volume_percent}%"
    except SpotifyException as e:
        return f"Couldn't set volume:: {e}"

