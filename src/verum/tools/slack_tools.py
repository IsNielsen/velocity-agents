import os
import requests
from crewai.tools import tool


def _post_slack(payload: dict) -> str:
    url = os.getenv("SLACK_WEBHOOK_URL")
    if not url:
        return "Error: SLACK_WEBHOOK_URL not set."
    resp = requests.post(url, json=payload, timeout=10)
    if resp.status_code == 200:
        return "Slack message sent."
    return f"Slack error {resp.status_code}: {resp.text}"


@tool("slack_notifier")
def slack_notifier(content: str) -> str:
    """Send a plain text or markdown message to Slack."""
    return _post_slack({"text": content})
