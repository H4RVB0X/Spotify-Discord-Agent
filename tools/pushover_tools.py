import config
import requests

def send_pushover_notification(message :str) -> str:
    """
    Sends a push notification to the user's phone via Pushover.
    Use this when the user asks to be notified or alerted about something.
    """
    url = "https://api.pushover.net/1/messages.json"
    payload = {
        "token": config.get_env("PUSHOVER_TOKEN"),
        "user": config.get_env("PUSHOVER_USER"),
        "message": message
    }
    response = requests.post(url, data=payload)
    if response.status_code == 200:
        return "Notification sent successfully"
    else:
        return f"Failed to send notification: {response.status_code}"
