import os
from crewai.tools import tool


def _docs_dir() -> str:
    return os.getenv("DOCS_PATH", "./docs")


@tool("write_docs")
def write_docs(filename: str, content: str) -> str:
    """
    Write or overwrite a documentation file.
    The base directory is set by the DOCS_PATH environment variable (default: ./docs).

    filename: relative path within the docs directory, e.g. 'features/auth.md'
    content: full markdown content
    """
    docs_dir = _docs_dir()
    path = os.path.join(docs_dir, filename)
    os.makedirs(os.path.dirname(path) if os.path.dirname(path) != path else docs_dir, exist_ok=True)
    with open(path, "w") as f:
        f.write(content)
    return f"Docs written: {path}"


@tool("read_docs")
def read_docs(filename: str) -> str:
    """
    Read an existing documentation file.
    The base directory is set by the DOCS_PATH environment variable (default: ./docs).

    filename: relative path, e.g. 'features/auth.md'
    """
    path = os.path.join(_docs_dir(), filename)
    if not os.path.exists(path):
        return f"File not found: {path}"
    with open(path) as f:
        return f.read()
