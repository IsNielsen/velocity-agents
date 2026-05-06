# Verum Crew Commands

## Check if models are running

Ollama runs on **Windows** (not inside WSL2). Get the Windows host IP first:

```bash
# Get Windows host IP
cat /etc/resolv.conf | grep nameserver | awk '{print $2}'
```

Then check each model:

```bash
# qwen2.5-coder (port 11434) — used by Stability's Coder agent
curl http://<host-ip>:11434/api/tags

# gemma4 (port 11435) — used by Stability's Tester/Disruptor and Finalize
curl http://<host-ip>:11435/api/tags
```

Or as a one-liner (auto-detects host IP):

```bash
HOST=$(cat /etc/resolv.conf | grep nameserver | awk '{print $2}')
curl -s http://$HOST:11434/api/tags | grep -o '"name":"[^"]*"' && \
curl -s http://$HOST:11435/api/tags | grep -o '"name":"[^"]*"'
```

---

## Run the crews

### Traction — find leads, post top 2 to Slack, add rest to Notion

```bash
crewai run
# or
uv run verum traction
# or
uv run traction
```

### Stability — plan, build, test, and audit an Approved Notion task

Requires both Ollama models to be running.

```bash
uv run verum stability
# or
uv run stability
```

### Finalize — write docs, close Notion task, notify Slack

Run after approving a Stability job via `/approve <job_id>` in Slack.

```bash
uv run verum finalize
# or
uv run finalize
```

---

## Typical full cycle

```
1. uv run traction        → leads posted to Slack, backlog added to Notion
2. (set a Notion task status to Approved)
3. uv run stability       → PR opened + security audit + Slack approval prompt
4. (send /approve <job_id> in Slack)
5. uv run finalize        → docs written, Notion task closed, Slack notified
```

---

## Other commands

```bash
crewai test               # test crew (2 iterations)
crewai test -n 5 -m gpt-4o
crewai train -n 5 -f training.json
crewai reset-memories -a  # reset all memories
crewai reset-memories -l  # long-term only
crewai replay -t <task_id>
```
