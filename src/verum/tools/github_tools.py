import os
import json
import subprocess
from crewai.tools import tool

REPO_PATHS = {
    "Vouch": "/home/quoth/verum/Vouch",
    "VerumApi": "/home/quoth/verum/VerumApi",
}
REPO_NAMES = {
    "Vouch": "IsNielsen/Vouch",
    "VerumApi": "IsNielsen/VerumApi",
}


def _run(cmd: list[str], cwd: str) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)


@tool("github_create_pr")
def github_create_pr(
    repo: str,
    branch_name: str,
    commit_title: str,
    pr_body: str,
    files_json: str,
) -> str:
    """
    Write code changes to disk and create a GitHub Pull Request.

    repo: 'Vouch' or 'VerumApi'
    branch_name: git branch, e.g. 'agent/fix-nonce-validation'
    commit_title: short commit message and PR title (under 72 chars)
    pr_body: full PR description in markdown (include summary and test plan)
    files_json: JSON array of {"path": "relative/path/file.ts", "content": "full file content"}
                All paths are relative to the repo root.

    Returns the PR URL on success, or an error message.
    """
    repo_path = REPO_PATHS.get(repo)
    if not repo_path:
        return f"Unknown repo '{repo}'. Must be 'Vouch' or 'VerumApi'."

    try:
        files = json.loads(files_json)
    except json.JSONDecodeError as e:
        return f"Invalid files_json — must be a JSON array: {e}"

    # Sync with main before branching
    _run(["git", "checkout", "main"], repo_path)
    _run(["git", "pull", "origin", "main"], repo_path)

    # Create branch (or switch to it if it already exists)
    result = _run(["git", "checkout", "-b", branch_name], repo_path)
    if result.returncode != 0:
        _run(["git", "checkout", branch_name], repo_path)

    # Write all files
    for f in files:
        full_path = os.path.join(repo_path, f["path"])
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, "w") as fp:
            fp.write(f["content"])

    # Stage, commit, push
    _run(["git", "add", "-A"], repo_path)
    commit = _run(["git", "commit", "-m", commit_title], repo_path)
    if "nothing to commit" in commit.stdout:
        return "No changes detected — nothing to commit."

    push = _run(["git", "push", "-u", "origin", branch_name], repo_path)
    if push.returncode != 0:
        return f"Push failed: {push.stderr}"

    # Create PR via GitHub CLI
    pr = _run(
        ["gh", "pr", "create", "--title", commit_title, "--body", pr_body,
         "--repo", REPO_NAMES[repo]],
        repo_path,
    )
    if pr.returncode == 0:
        return f"PR created: {pr.stdout.strip()}"
    return f"PR creation failed: {pr.stderr}"
