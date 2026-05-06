import os
import threading
import time
from datetime import datetime

import requests

from verum.tools.notion_tools import NOTION_DB_ID, NOTION_BASE, _headers

_stability_lock = threading.Lock()
_traction_lock = threading.Lock()


def _fetch_approved_tasks() -> list[dict]:
    resp = requests.post(
        f"{NOTION_BASE}/databases/{NOTION_DB_ID}/query",
        headers=_headers(),
        json={"filter": {"property": "Status", "status": {"equals": "Approved"}}},
        timeout=10,
    )
    resp.raise_for_status()
    tasks = []
    for page in resp.json().get("results", []):
        props = page["properties"]
        title_items = props.get("Project name", {}).get("title", [])
        title = title_items[0]["text"]["content"] if title_items else "Untitled"
        task_type = (props.get("Task Type", {}).get("select") or {}).get("name", "Engineering")
        priority = (props.get("Priority", {}).get("select") or {}).get("name", "Medium")
        tasks.append({"id": page["id"], "title": title, "task_type": task_type, "priority": priority})
    return tasks


def _run_stability():
    from verum.crews.stability.stability_crew import StabilityCrew
    from verum.main import VERUM_CONTEXT
    StabilityCrew().crew().kickoff(inputs={"company_description": VERUM_CONTEXT})


def _run_traction(task: dict):
    from verum.crews.traction.traction_crew import TractionCrew
    from verum.main import VERUM_CONTEXT
    TractionCrew().crew().kickoff(inputs={
        "company_description": VERUM_CONTEXT,
        "datetime": datetime.now().strftime("%B %d, %Y"),
        "research_brief": task["title"],
        "notion_task_id": task["id"],
    })


def _locked_run(lock: threading.Lock, fn, *args):
    try:
        fn(*args)
    finally:
        lock.release()


def poll_once():
    for task in _fetch_approved_tasks():
        if task["task_type"] == "Sales":
            if _traction_lock.acquire(blocking=False):
                threading.Thread(
                    target=_locked_run,
                    args=(_traction_lock, _run_traction, task),
                    daemon=True,
                ).start()
            else:
                print(f"Traction busy — skipping '{task['title']}'")
        else:
            if _stability_lock.acquire(blocking=False):
                threading.Thread(
                    target=_locked_run,
                    args=(_stability_lock, _run_stability),
                    daemon=True,
                ).start()
            else:
                print(f"Stability busy — skipping '{task['title']}'")


def run_poller():
    interval = int(os.getenv("POLLER_INTERVAL_SECONDS", "30"))
    print(f"Poller started — checking Notion every {interval}s")
    while True:
        try:
            poll_once()
        except Exception as e:
            print(f"Poller error: {e}")
        time.sleep(interval)
