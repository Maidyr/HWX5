import json
import os
import urllib.request

NOTIFICATION_URL = os.getenv("NOTIFICATION_URL", "http://localhost:9000/notify")


def notify_user(email: str, text: str) -> None:
    """Отправить уведомление пользователю по HTTP."""
    payload = json.dumps({"email": email, "text": text}).encode("utf-8")
    request = urllib.request.Request(
        NOTIFICATION_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=5) as response:
        response.read()
