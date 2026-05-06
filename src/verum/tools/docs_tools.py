import os
from crewai.tools import tool

DOCS_DIR = "/home/quoth/verum/docs"


@tool("write_docs")
def write_docs(filename: str, content: str) -> str:
    """
    Write or overwrite a documentation file in /verum/docs/.
    Creates subdirectories as needed.

    filename: relative path within /verum/docs/, e.g. 'api/vouch-challenge.md'
    content: full markdown content
    """
    path = os.path.join(DOCS_DIR, filename)
    os.makedirs(os.path.dirname(path) if os.path.dirname(path) else DOCS_DIR, exist_ok=True)
    with open(path, "w") as f:
        f.write(content)
    return f"Docs written: {path}"


@tool("read_docs")
def read_docs(filename: str) -> str:
    """
    Read an existing documentation file from /verum/docs/.

    filename: relative path, e.g. 'api/vouch-challenge.md'
    """
    path = os.path.join(DOCS_DIR, filename)
    if not os.path.exists(path):
        return f"File not found: {path}"
    with open(path) as f:
        return f.read()
