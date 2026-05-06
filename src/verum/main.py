#!/usr/bin/env python
"""
Entry points for the agentic dev pipeline.

  uv run bot       — Start the Slack bot (main entry point)
  uv run pipeline  — Manually kick off the pipeline with a prompt
  uv run watcher   — Start the PR merge watcher (run alongside the bot)
"""
import sys


def run_bot():
    """Start the Slack Socket Mode bot. Listens for DMs and kicks off the pipeline."""
    from verum.bot import run_bot as _run
    _run()


def run_pipeline():
    """Manually run the pipeline from the command line with a typed prompt."""
    import os
    prompt = input("What do you want to build? ").strip()
    if not prompt:
        print("No input provided.")
        sys.exit(1)

    from verum.crews.pipeline.pipeline_crew import PipelineCrew
    PipelineCrew().crew().kickoff(inputs={
        "request": prompt,
        "repo_path": os.getenv("TARGET_REPO_PATH", ""),
        "plan_output": "",
        "code_output": "",
    })


def run_watcher():
    """Start the PR merge watcher. Polls GitHub and triggers the Docs agent on merge."""
    from verum.pr_watcher import run_watcher as _run
    _run()


if __name__ == "__main__":
    commands = {"bot": run_bot, "pipeline": run_pipeline, "watcher": run_watcher}
    cmd = sys.argv[1] if len(sys.argv) > 1 else "bot"
    if cmd in commands:
        commands[cmd]()
    else:
        print(f"Unknown command '{cmd}'. Use: bot, pipeline, watcher")
        sys.exit(1)
