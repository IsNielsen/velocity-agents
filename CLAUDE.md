# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Project Is

Verum is a CrewAI-powered sales intelligence tool for **Verum** (formerly Vouch), a biometric fraud prevention API for fintech platforms (verumnorth.com). The crew autonomously researches fintech fraud prospects and delivers strategic pitches via Slack.

## Commands

```bash
# Install dependencies
crewai install        # or: uv sync

# Run the crew
crewai run            # or: uv run verum

# Test the crew (2 iterations by default)
crewai test
crewai test -n 5 -m gpt-4o

# Train the crew
crewai train -n 5 -f training.json

# Reset memories
crewai reset-memories -a   # all
crewai reset-memories -l   # long-term only

# Replay from a specific task
crewai replay -t <task_id>
```

## Architecture

The crew runs **sequentially** with two agents and two tasks:

1. **CRO agent** (`gemini/gemini-2.5-pro-exp-03-25` with Google Search grounding) — runs `sales_research_task`, finds 10 fintech prospects bleeding money to fraud and drafts Mark Cuban-style pitches.
2. **CTO agent** (`ollama/gemma4:latest` locally via `http://localhost:11434`, with `reasoning=True`) — runs `slack_strategy_task`, picks the top 2 targets and sends the formatted message via `slack_notifier` tool.

The `slack_notifier` is a `@tool`-decorated method defined directly in `crew.py` (not in `tools/`). It posts to `SLACK_WEBHOOK_URL`.

## Key Files

- `src/verum/crew.py` — `LatestAiDevelopment` crew class; LLM setup, agent/task wiring, Slack tool
- `src/verum/main.py` — Entry point; defines `VERUM_CONTEXT` (canonical brand description injected as `{company_description}`)
- `src/verum/config/agents.yaml` — CRO and CTO agent personas (Mark Cuban / Bill Gates)
- `src/verum/config/tasks.yaml` — Task descriptions referencing `{datetime}` and `{company_description}`
- `knowledge/user_preference.txt` — Crew-level knowledge source (user profile)

## Required Environment Variables

```
GEMINI_API_KEY=...        # For CRO agent (Gemini 2.5 Pro)
SLACK_WEBHOOK_URL=...     # For CTO agent's Slack notifications
MODEL=ollama/gemma4:latest  # Optional override for local LLM
```

Ollama must be running locally on port 11434 for the CTO agent.

## CrewAI Patterns in Use

- Always use `crewai.LLM` (never `ChatOpenAI`)
- Config access requires `# type: ignore[index]` (see `crew.py` — currently omitted but needed if type checking is added)
- Tools defined with `@tool` decorator inline in the crew class are valid; `tools/custom_tool.py` is a scaffold, not used
- The `slack_notifier` tool is missing a `requests` import in `crew.py` — add `import requests` if modifying that file

## Before Modifying CrewAI Code

Per `AGENTS.md`: always check the installed version (`uv run python -c "import crewai; print(crewai.__version__)"`), then consult live docs at `https://docs.crewai.com/en/concepts/<feature>` — training data patterns may be outdated.
