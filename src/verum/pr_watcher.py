"""
PR Watcher — polls GitHub every 2 minutes for merged PRs and triggers the Docs agent.

State is persisted to output/pending_prs.json so restarts don't lose tracked PRs.

Usage:
    uv run watcher          # start as a background service alongside the bot
    python -m verum.pr_watcher   # direct
"""

import json
import os
import time
import threading
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

STATE_FILE = Path(__file__).parent.parent.parent / "output" / "pending_prs.json"
POLL_INTERVAL = int(os.getenv("PR_POLL_INTERVAL_SECONDS", "120"))


def _gh_headers() -> dict:
    token = os.getenv("GITHUB_TOKEN", "")
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def _repo_name() -> str:
    return f"{os.getenv('GITHUB_OWNER', '')}/{os.getenv('GITHUB_REPO', '')}"


def load_state() -> dict:
    """Load pending PRs from disk. Returns {pr_number: notion_task_ids_csv}."""
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text())
        except json.JSONDecodeError:
            pass
    return {}


def save_state(state: dict) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2))


def track_pr(pr_number: int | str, notion_task_ids: str = "") -> None:
    """Register a PR number for merge watching. Called by the bot after a PR is created."""
    state = load_state()
    state[str(pr_number)] = notion_task_ids
    save_state(state)
    print(f"[pr_watcher] Now tracking PR #{pr_number}")


def _check_pr_merged(pr_number: str) -> bool:
    repo = _repo_name()
    resp = requests.get(
        f"https://api.github.com/repos/{repo}/pulls/{pr_number}",
        headers=_gh_headers(),
        timeout=10,
    )
    if resp.status_code != 200:
        print(f"[pr_watcher] GitHub API error for PR #{pr_number}: {resp.status_code}")
        return False
    data = resp.json()
    return data.get("merged", False)


def _run_docs_agent(pr_number: str, notion_task_ids: str) -> None:
    repo = _repo_name()
    pr_url = f"https://github.com/{repo}/pull/{pr_number}"
    pr_context = (
        f"PR #{pr_number} has been merged.\n"
        f"PR URL: {pr_url}\n"
        f"Related Notion task IDs: {notion_task_ids or 'unknown'}\n"
    )
    print(f"[pr_watcher] PR #{pr_number} merged — triggering Docs agent...")
    from verum.crews.pipeline.pipeline_crew import PipelineCrew
    PipelineCrew().docs_crew().kickoff(inputs={"pr_context": pr_context})
    print(f"[pr_watcher] Docs agent done for PR #{pr_number}.")


def poll_once() -> None:
    state = load_state()
    if not state:
        return

    merged = []
    for pr_number, notion_task_ids in state.items():
        if _check_pr_merged(pr_number):
            merged.append((pr_number, notion_task_ids))

    for pr_number, notion_task_ids in merged:
        threading.Thread(
            target=_run_docs_agent,
            args=(pr_number, notion_task_ids),
            daemon=True,
        ).start()
        del state[pr_number]

    if merged:
        save_state(state)


def run_watcher() -> None:
    print(f"[pr_watcher] Started. Polling every {POLL_INTERVAL}s for merged PRs.")
    while True:
        try:
            poll_once()
        except Exception as e:
            print(f"[pr_watcher] Error: {e}")
        time.sleep(POLL_INTERVAL)
