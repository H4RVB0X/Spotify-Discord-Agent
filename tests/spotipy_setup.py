import spotipy
from spotipy.oauth2 import SpotifyOAuth
import config

scope = "user-read-currently-playing user-read-recently-played user-read-playback-state user-modify-playback-state"

auth_manager = SpotifyOAuth(
    client_id = config.get_env("SPOTIFY_CLIENT_ID"),
    client_secret = config.get_env("SPOTIFY_CLIENT_SECRET"),
    redirect_uri = "http://127.0.0.1:5000/callback",
    scope = scope
)

sp = spotipy.Spotify(auth_manager=auth_manager)

# make one simple call, just to trigger the browser auth flow
current = sp.current_user()
print(current)

# now get the actual refresh token out of the auth_manager
print(auth_manager.get_cached_token())