"""
Slack Socket Mode bot.

DM the bot with any request to kick off the full pipeline:
  Planner → Coder → Reviewer

After the Reviewer opens a PR, merge it on GitHub — the PR watcher will
automatically trigger the Docs agent.
"""
import os
import threading

from dotenv import load_dotenv
load_dotenv()

from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

app = App(token=os.environ["SLACK_BOT_TOKEN"])


@app.event("message")
def handle_dm(event, say):
    if event.get("channel_type") != "im" or event.get("bot_id"):
        return
    text = event.get("text", "").strip()
    if not text:
        return

    say(f"Got it! Starting the pipeline for: _{text}_\nI'll post updates in Slack as each step completes.")
    threading.Thread(target=_run_pipeline, args=(text,), daemon=True).start()


def _run_pipeline(request: str):
    import os
    from verum.crews.pipeline.pipeline_crew import PipelineCrew
    PipelineCrew().crew().kickoff(inputs={
        "request": request,
        "repo_path": os.getenv("TARGET_REPO_PATH", ""),
        "plan_output": "",
        "code_output": "",
    })


def run_bot():
    SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"]).start()
