import os
import requests
from crewai.tools import tool

NOTION_BASE = "https://api.notion.com/v1"


def _db_id() -> str:
    db_id = os.getenv("NOTION_DATABASE_ID", "")
    if not db_id:
        raise RuntimeError("NOTION_DATABASE_ID not set in .env.")
    return db_id


def _headers() -> dict:
    key = os.getenv("NOTION_API_KEY")
    if not key:
        raise RuntimeError("NOTION_API_KEY not set.")
    return {
        "Authorization": f"Bearer {key}",
        "Notion-Version": "2022-06-28",
        "Content-Type": "application/json",
    }


@tool("notion_read_tasks")
def notion_read_tasks(status: str) -> str:
    """
    Read tasks from the Notion Backlog database filtered by Status.
    Valid status values: 'Pending', 'Approved', 'In progress', 'Done'
    Returns each task's ID, title, and priority, sorted by priority descending.
    """
    resp = requests.post(
        f"{NOTION_BASE}/databases/{_db_id()}/query",
        headers=_headers(),
        json={
            "filter": {"property": "Status", "status": {"equals": status}},
            "sorts": [{"property": "Priority", "direction": "descending"}],
        },
        timeout=10,
    )
    if resp.status_code != 200:
        return f"Notion API error {resp.status_code}: {resp.text}"

    results = resp.json().get("results", [])
    if not results:
        return f"No tasks with status '{status}'."

    lines = []
    for page in results:
        props = page["properties"]
        title_items = props.get("Project name", {}).get("title", [])
        title = title_items[0]["text"]["content"] if title_items else "Untitled"
        priority_sel = props.get("Priority", {}).get("select")
        priority = priority_sel["name"] if priority_sel else "None"
        task_type = (props.get("Task Type", {}).get("select") or {}).get("name", "Engineering")
        lines.append(f"ID: {page['id']} | Priority: {priority} | Type: {task_type} | Title: {title}")

    return "\n".join(lines)


@tool("notion_update_status")
def notion_update_status(page_id: str, status: str) -> str:
    """
    Update the Status of a Notion backlog task.
    Valid status values: 'Pending', 'Approved', 'In progress', 'Done'
    page_id: the Notion page ID returned by notion_read_tasks
    """
    resp = requests.patch(
        f"{NOTION_BASE}/pages/{page_id}",
        headers=_headers(),
        json={"properties": {"Status": {"status": {"name": status}}}},
        timeout=10,
    )
    if resp.status_code == 200:
        return f"Task {page_id} updated to '{status}'."
    return f"Failed to update task: {resp.status_code} {resp.text}"


@tool("notion_add_task")
def notion_add_task(title: str, priority: str = "Medium") -> str:
    """
    Add a new task to the Notion Backlog with status 'Pending'.
    title: the task title
    priority: 'High', 'Medium', or 'Low'
    """
    resp = requests.post(
        f"{NOTION_BASE}/pages",
        headers=_headers(),
        json={
            "parent": {"database_id": _db_id()},
            "properties": {
                "Project name": {"title": [{"text": {"content": title}}]},
                "Status": {"status": {"name": "Pending"}},
                "Priority": {"select": {"name": priority}},
            },
        },
        timeout=10,
    )
    if resp.status_code == 200:
        page_id = resp.json().get("id", "unknown")
        return f"Task added to Pending: '{title}' (ID: {page_id})"
    return f"Failed to add task: {resp.status_code} {resp.text}"


@tool("notion_add_task_typed")
def notion_add_task_typed(title: str, priority: str = "Medium", task_type: str = "Engineering") -> str:
    """
    Add a new task to the Notion Backlog with status 'Pending' and a Task Type tag.
    title: the task title
    priority: 'High', 'Medium', or 'Low'
    task_type: 'Engineering' or 'Sales'
    """
    resp = requests.post(
        f"{NOTION_BASE}/pages",
        headers=_headers(),
        json={
            "parent": {"database_id": _db_id()},
            "properties": {
                "Project name": {"title": [{"text": {"content": title}}]},
                "Status": {"status": {"name": "Pending"}},
                "Priority": {"select": {"name": priority}},
                "Task Type": {"select": {"name": task_type}},
            },
        },
        timeout=10,
    )
    if resp.status_code == 200:
        page_id = resp.json().get("id", "unknown")
        return f"Task added: '{title}' | Type: {task_type} | Priority: {priority} | ID: {page_id}"
    return f"Failed to add task: {resp.status_code} {resp.text}"
