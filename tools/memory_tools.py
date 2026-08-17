from storage.sqlite_store import store
from collections import Counter
from datetime import datetime

def plays_on(start_date: str, end_date: str = None) -> str:
    """
    Returns plays between start_date and end_date (inclusive), both in YYYY-MM-DD format.
    If end_date is omitted, returns plays for start_date only.
    """

    if end_date is None:
        end_date = start_date

    start = start_date + "T00:00:00Z"
    end = end_date + "T23:59:59Z"

    rows = store.get_plays(start, end)

    if not rows:
        return "No plays found in that date range"

    lines = []
    for row in rows:
        track = row[1]
        artist = row[2]
        played_at = row[3]
        duration_ms = row[4]

        minutes = duration_ms // 60000
        seconds = (duration_ms % 60000) // 1000

        lines.append(f"{track} by {artist} — {played_at} ({minutes}:{seconds:02d})")

    return "\n".join(lines)


def search_plays(track_name: str = None, artist_name: str = None) -> str:
    """
    Searches the user's listening history by track name, artist name, or both.
    You don't need to provide both — search by track only, artist only, or both together for a more specific match.
    """

    rows = store.search_plays(track_name=track_name, artist_name=artist_name)

    if not rows:
        return "No matching plays found"

    lines = []
    for row in rows:
        track = row[1]
        artist = row[2]
        played_at = row[3]
        duration_ms = row[4]

        minutes = duration_ms // 60000
        seconds = (duration_ms % 60000) // 1000

        lines.append(f"{track} by {artist} — {played_at} ({minutes}:{seconds:02d})")

    return "\n".join(lines)


def top_artists(start_date: str, end_date: str, limit: int = 5) -> str:
    """
    Returns the user's most-played artists between start and end (both ISO date strings, e.g. YYYY-MM-DD), ranked by number of plays.
    limit controls how many artists to return, defaults to 5.
    """

    start = start_date + "T00:00:00Z"
    end = end_date + "T23:59:59Z"

    rows = store.get_plays(start, end)

    if not rows:
        return "No plays found in that date range."

    artist_names=[row[2] for row in rows]

    counter = Counter(artist_names)
    top = counter.most_common(limit)

    lines = []

    for artist, count in top:
        lines.append(f"{artist} — {count} plays")

    return "\n".join(lines)


def top_tracks(start_date: str, end_date: str, limit: int = 5) -> str:
    """
    Returns the user's most-played tracks between start and end (both
    ISO date strings, e.g. YYYY-MM-DD), ranked by number of plays.
    limit controls how many tracks to return, defaults to 5.
    """

    start = start_date + "T00:00:00Z"
    end = end_date + "T23:59:59Z"

    rows = store.get_plays(start, end)

    if not rows:
        return "No plays found in that date range."

    track_names = [row[1] for row in rows]

    counter = Counter(track_names)
    top = counter.most_common(limit)

    lines = []

    for track, count in top:
        lines.append(f"{track} — {count} plays")

    return "\n".join(lines)


def total_listening_time(start_date: str, end_date: str) -> str:
    """
    Returns the duration of time spent listening to music between the two dates.
    """

    start = start_date + "T00:00:00Z"
    end = end_date + "T23:59:59Z"

    rows = store.get_plays(start, end)

    if not rows:
        return "No plays found in that date range"

    total_ms = 0

    for row in rows:
        total_ms += row[4]

    total_minutes = total_ms // 60000
    hours = total_minutes // 60
    minutes = total_minutes % 60

    return f"You listened for a total of {hours} hours and {minutes} minutes in that date range."


def listening_by_hour(start_date: str, end_date: str) -> str:
    """
    Used to show which hours of the day the user listens to music to the most between the two dates.
    """
    start = start_date + "T00:00:00Z"
    end = end_date + "T23:59:59Z"

    rows = store.get_plays(start, end)

    if not rows:
        return "No plays found in that date range."

    hours = []
    for row in rows:
        played_at = row[3]
        parsed = datetime.fromisoformat(played_at)
        hours.append(parsed.hour)

    counter = Counter(hours)
    top = counter.most_common(5)   # top 5 most common hours

    lines = []
    for hour, count in top:
        lines.append(f"{hour}:00 — {count} plays")

    return "\n".join(lines)


def listening_by_day(start_date: str, end_date: str) -> str:
    """
    Used to fetch which day the user listens to the most music between the two dates
    """
    start = start_date + "T00:00:00Z"
    end = end_date + "T23:59:59Z"

    rows = store.get_plays(start, end)

    if not rows:
        return "No plays found in that date range."

    days = []
    for row in rows:
        played_at = row[3]
        parsed = datetime.fromisoformat(played_at)
        days.append(parsed.strftime("%A"))

    counter = Counter(days)
    top = counter.most_common(7)   # all 7 days, ranked

    lines = []
    for day, count in top:
        lines.append(f"{day} — {count} plays")

    return "\n".join(lines)