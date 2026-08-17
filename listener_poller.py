import asyncio
from tools.spotify_tools import _get_recently_played_raw
from storage.sqlite_store import store

POLL_INTERVAL_SECONDS = 900

async def run_poller():
    while True:
        try:
            result = _get_recently_played_raw(limit=50)

            for item in result["items"]:

                track_id     = item["track"]["id"]
                track_name   = item["track"]["name"]
                artist_name  = item["track"]["artists"][0]["name"]
                played_at    = item["played_at"]
                duration_ms  = item["track"]["duration_ms"]
                store.save_play(track_id, track_name, artist_name, played_at, duration_ms)

            print(f"[poller] checked recently played, saved any new plays")

        except Exception as e:
            print(f"[poller] error while polling: {e}")

        await asyncio.sleep(POLL_INTERVAL_SECONDS)
