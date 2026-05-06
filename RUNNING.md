# Running the Verum Agents

Three crews, each with a distinct job. Run them in order: **Traction → Stability → Finalize**.

---

## Prerequisites

### 1. Install dependencies

```bash
crewai install   # or: uv sync
```

### 2. Set environment variables

Copy `.env` and fill in your values (a `.env` already exists in this repo):

| Variable | Used by |
|---|---|
| `GEMINI_API_KEY` | Traction, Stability |
| `SLACK_WEBHOOK_URL` | Traction, Stability, Finalize |
| `NOTION_API_KEY` | Traction, Stability, Finalize |
| `SUPABASE_URL` | Finalize |
| `SUPABASE_SERVICE_ROLE_KEY` | Finalize |

### 3. Start Ollama (Stability + Finalize only)

Two models must be running on separate ports:

```bash
# Port 11434 — used by Stability's Coder agent
ollama serve --port 11434   # model: qwen2.5-coder:7b

# Port 11435 — used by Stability's Tester/Disruptor and Finalize
ollama serve --port 11435   # model: gemma4:latest
```

Pull the models if you haven't already:

```bash
ollama pull qwen2.5-coder:7b
ollama pull gemma4:latest
```

---

## The Three Crews

### Traction — find leads and Slack the top 2

**When to run:** Daily or on-demand to generate outbound pipeline.

**What it does:**
1. **CRO** (Gemini 2.5 Flash + Google Search) researches fintech companies bleeding money to fraud and drafts pitches.
2. **CTO** picks the top 2 targets, posts them to Slack, and adds the rest to the Notion backlog.

**Output:** `output/traction_leads.md` + Slack message.

```bash
crewai run          # default entry point
# or
uv run verum traction
# or
uv run traction
```

---

### Stability — plan, build, test, and audit a Notion task

**When to run:** When there are `Approved` tasks in the Notion backlog.

**What it does (sequentially):**
1. **CTO** reads the highest-priority `Approved` Notion task and writes a plan → `output/stability_plan.md`
2. **Coder** (qwen2.5-coder:7b, port 11434) implements the plan and opens a GitHub PR.
3. **Tester** (gemma4, port 11435) runs HTTP probes and latency tests against the local API.
4. **Disruptor** (Gemini) performs a security audit → `output/security_audit.md`, then posts a Slack message asking for founder approval.

```bash
uv run verum stability
# or
uv run stability
```

After running, check Slack for the approval prompt. Use `/approve <job_id>` in Slack to queue finalization.

---

### Finalize — write docs, close the Notion task, and notify Slack

**When to run:** After approving a Stability job via Slack (`/approve <job_id>`).

**What it does:**
- Polls Supabase for `approved` + `pending` jobs.
- For each job: **Docs agent** (gemma4, port 11435) writes documentation, marks the Notion task `Done`, and posts a completion summary to Slack.
- Marks the Supabase job `processed`.

```bash
uv run verum finalize
# or
uv run finalize
```

If no jobs are waiting, you'll see: `No approved jobs waiting. Check Slack — did you run /approve <job_id>?`

---

## Other Commands

```bash
# Run 2 test iterations (uses Gemini by default)
crewai test

# Run 5 test iterations with a specific model
crewai test -n 5 -m gpt-4o

# Train the crew
crewai train -n 5 -f training.json

# Reset CrewAI memories
crewai reset-memories -a   # all memories
crewai reset-memories -l   # long-term only

# Replay from a specific task ID
crewai replay -t <task_id>
```

---

## Typical Full Cycle

```
1. uv run traction        → leads in Slack + Notion backlog populated
2. (approve a task in Notion → set status to Approved)
3. uv run stability       → PR opened + security audit + Slack approval request
4. (respond /approve <job_id> in Slack)
5. uv run finalize        → docs written, Notion closed, Slack notified
```
