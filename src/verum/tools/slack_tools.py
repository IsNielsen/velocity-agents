import os
import uuid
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
    """Send a plain text or markdown message to the founder's Slack channel."""
    return _post_slack({"text": content})


@tool("slack_ask_approval")
def slack_ask_approval(report: str, notion_task_id: str, implementation_context: str) -> str:
    """
    Send a security audit report to Slack and request founder approval.
    Writes a pending approval record to Supabase so the webhook can match it.

    report: full security audit report (will be truncated to 2500 chars in Slack)
    notion_task_id: Notion page ID of the task under review
    implementation_context: summary of what was built (PR URL, files changed, etc.)
    """
    job_id = str(uuid.uuid4())[:8]

    message = (
        f"*Security Audit — Awaiting Your Approval*\n"
        f"Job ID: `{job_id}` | Notion Task: `{notion_task_id}`\n\n"
        f"{report[:2500]}\n\n"
        f"---\n"
        f"To approve:  DM me `approve {job_id}`\n"
        f"To reject:   DM me `reject {job_id} <reason>`"
    )
    slack_result = _post_slack({"text": message})

    # Write to Supabase so the webhook can match by job_id
    try:
        from supabase import create_client
        client = create_client(
            os.getenv("SUPABASE_URL", ""),
            os.getenv("SUPABASE_SERVICE_ROLE_KEY", ""),
        )
        client.table("agent_jobs").insert({
            "job_type": "awaiting_approval",
            "status": "pending",
            "payload": {
                "job_id": job_id,
                "notion_task_id": notion_task_id,
                "implementation_context": implementation_context,
            },
        }).execute()
        supabase_result = "Pending approval written to Supabase."
    except Exception as e:
        supabase_result = f"Supabase write failed: {e}"

    return f"Job ID: {job_id}\nSlack: {slack_result}\nSupabase: {supabase_result}"
