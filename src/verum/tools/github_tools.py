import os
import json
import requests
import subprocess
from crewai.tools import tool

GITHUB_API = "https://api.github.com"


def _repo_path() -> str:
    path = os.getenv("TARGET_REPO_PATH", "")
    if not path:
        raise RuntimeError("TARGET_REPO_PATH not set. Set it to your local repo path in .env.")
    return path


def _repo_name() -> str:
    owner = os.getenv("GITHUB_OWNER", "")
    repo = os.getenv("GITHUB_REPO", "")
    if not owner or not repo:
        raise RuntimeError("GITHUB_OWNER and GITHUB_REPO must be set in .env.")
    return f"{owner}/{repo}"


def _gh_headers() -> dict:
    token = os.getenv("GITHUB_TOKEN", "")
    if not token:
        raise RuntimeError("GITHUB_TOKEN not set in .env.")
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def _run(cmd: list[str], cwd: str) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)


@tool("github_commit_files")
def github_commit_files(branch_name: str, commit_message: str, files_json: str) -> str:
    """
    Write code changes to disk and commit them to a new git branch.

    branch_name: git branch name, e.g. 'agent/add-auth-endpoint'
    commit_message: short commit message (under 72 chars)
    files_json: JSON array of {"path": "relative/path/file.py", "content": "full file content"}
                All paths are relative to the repo root (TARGET_REPO_PATH).

    Returns the branch name and commit SHA on success, or an error message.
    """
    repo_path = _repo_path()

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
        os.makedirs(os.path.dirname(full_path) or repo_path, exist_ok=True)
        with open(full_path, "w") as fp:
            fp.write(f["content"])

    # Stage and commit
    _run(["git", "add", "-A"], repo_path)
    commit = _run(["git", "commit", "-m", commit_message], repo_path)
    if "nothing to commit" in commit.stdout:
        return "No changes detected — nothing to commit."

    # Push
    push = _run(["git", "push", "-u", "origin", branch_name], repo_path)
    if push.returncode != 0:
        return f"Push failed: {push.stderr}"

    sha_result = _run(["git", "rev-parse", "--short", "HEAD"], repo_path)
    sha = sha_result.stdout.strip()
    return f"Committed and pushed to branch '{branch_name}' (SHA: {sha})"


@tool("github_create_pr")
def github_create_pr(branch_name: str, title: str, body: str) -> str:
    """
    Open a GitHub Pull Request from branch_name into main.

    branch_name: the branch with your committed changes
    title: PR title (under 72 chars)
    body: PR description in markdown (include summary and test plan)

    Returns the PR URL on success, or an error message.
    """
    repo = _repo_name()
    resp = requests.post(
        f"{GITHUB_API}/repos/{repo}/pulls",
        headers=_gh_headers(),
        json={
            "title": title,
            "body": body,
            "head": branch_name,
            "base": "main",
        },
        timeout=15,
    )
    if resp.status_code == 201:
        data = resp.json()
        return f"PR created: {data['html_url']} (#{data['number']})"
    return f"PR creation failed ({resp.status_code}): {resp.text}"


@tool("github_read_diff")
def github_read_diff(pr_number_or_branch: str) -> str:
    """
    Read the diff for a PR number or branch name.

    pr_number_or_branch: a PR number (e.g. '42') or branch name (e.g. 'agent/my-feature')

    Returns the unified diff (truncated to 8000 chars) or an error message.
    """
    repo = _repo_name()

    # If it looks like a number, fetch the PR diff
    if str(pr_number_or_branch).isdigit():
        resp = requests.get(
            f"{GITHUB_API}/repos/{repo}/pulls/{pr_number_or_branch}/files",
            headers=_gh_headers(),
            timeout=15,
        )
        if resp.status_code != 200:
            return f"GitHub API error ({resp.status_code}): {resp.text}"

        files = resp.json()
        parts = []
        for f in files:
            patch = f.get("patch", "(binary or no diff)")
            parts.append(f"--- {f['filename']} (+{f['additions']} -{f['deletions']})\n{patch}")
        diff = "\n\n".join(parts)
    else:
        # Compare branch against main using local git
        repo_path = _repo_path()
        result = _run(
            ["git", "diff", f"main...{pr_number_or_branch}"],
            repo_path,
        )
        if result.returncode != 0:
            return f"git diff failed: {result.stderr}"
        diff = result.stdout

    if not diff.strip():
        return "No diff found."
    return diff[:8000] + ("\n[truncated]" if len(diff) > 8000 else "")
