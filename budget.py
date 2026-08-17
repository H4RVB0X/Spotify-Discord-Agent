import time
import datetime

COOLDOWN_SECONDS = 3
last_message_time = {}

def check_cooldown(user_id: str) -> bool:
    """
    Returns True if the user is allowed to message now, False if they're on cooldown.
    Only updates the timestamp when a message is actually allowed through.
    """

    now = time.time()
    last_time = last_message_time.get(user_id)

    if last_time is not None and (now - last_time) < COOLDOWN_SECONDS:
        return False

    last_message_time[user_id] = now
    return True

DAILY_TOKEN_BUDGET=150000
daily_usage = {"date": None, "tokens": 0}

def _reset_if_new_day():
    today = datetime.date.today()
    if daily_usage["date"] != today:
        daily_usage["date"] = today
        daily_usage["tokens"] = 0

def is_allowed() -> bool:
    """
    Returns True if today's token usage is still under the daily budget.
    """
    _reset_if_new_day()
    return daily_usage["tokens"] < DAILY_TOKEN_BUDGET

def record_usage(tokens: int):
    """
    Adds the given token count to today's running total.
    """
    _reset_if_new_day()
    daily_usage["tokens"] += tokens