import os
import threading

from dotenv import load_dotenv
load_dotenv()

from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

from verum.main import VERUM_CONTEXT

app = App(token=os.environ["SLACK_BOT_TOKEN"])


@app.event("message")
def handle_dm(event, say):
    if event.get("channel_type") != "im" or event.get("bot_id"):
        return
    text = event.get("text", "").strip()
    if not text:
        return

    parts = text.lower().split()
    if parts[0] in ("approve", "/approve") and len(parts) >= 2:
        job_id = parts[1]
        say(f"Approving job `{job_id}`... running finalize now.")
        threading.Thread(target=_run_approve, args=(job_id, say), daemon=True).start()
    else:
        say("Got it — analyzing and creating tasks in Notion...")
        threading.Thread(target=_run_intake, args=(text,), daemon=True).start()


def _run_intake(problem: str):
    from verum.crews.intake.intake_crew import IntakeCrew
    IntakeCrew().crew().kickoff(inputs={
        "problem_description": problem,
        "company_description": VERUM_CONTEXT,
    })


def _run_approve(job_id: str, say):
    from supabase import create_client
    from verum.crews.finalize.finalize_crew import FinalizeCrew

    client = create_client(
        os.environ["SUPABASE_URL"],
        os.environ["SUPABASE_SERVICE_ROLE_KEY"],
    )

    result = (
        client.table("agent_jobs")
        .select("*")
        .eq("payload->>job_id", job_id)
        .eq("job_type", "awaiting_approval")
        .eq("status", "pending")
        .execute()
    )
    jobs = result.data or []

    if not jobs:
        say(f"No pending job found with ID `{job_id}`.")
        return

    job = jobs[0]
    client.table("agent_jobs").update({"job_type": "approved"}).eq("id", job["id"]).execute()

    payload = job.get("payload", {})
    context = (
        f"Notion Task ID: {payload.get('notion_task_id', 'unknown')}\n"
        f"{payload.get('implementation_context', 'No context stored.')}"
    )

    FinalizeCrew().crew().kickoff(inputs={
        "implementation_context": context,
        "company_description": VERUM_CONTEXT,
    })

    client.table("agent_jobs").update({"status": "processed"}).eq("id", job["id"]).execute()
    say(f"Job `{job_id}` finalized.")


def run_bot():
    SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"]).start()
