#!/usr/bin/env python
import sys
from datetime import datetime

VERUM_CONTEXT = """
Verum (formerly Vouch) is a biometric fraud prevention API for fintech platforms.
Domain: verumnorth.com
Stack: Next.js (Vouch site), Hono/Node.js (VerumApi), Supabase, WebAuthn/Passkeys.
Product: Uses built-in phone biometrics (passkeys) to verify human presence at transaction time.
Key Selling Point: No PII storage, hardware-level security, prevents identity theft and repudiation.
B2B API: /vouch/challenge → /vouch/verify flow returns a post-quantum signed receipt.
"""


def run():
    """Traction: find fraud leads, Slack top 2, backfill Notion backlog."""
    from verum.crews.traction.traction_crew import TractionCrew
    TractionCrew().crew().kickoff(inputs={
        "company_description": VERUM_CONTEXT,
        "datetime": datetime.now().strftime("%B %d, %Y"),
        "research_brief": "",
        "notion_task_id": "",
    })


def run_stability():
    """Stability: pick highest-priority Approved Notion task, plan, build, test, audit."""
    from verum.crews.stability.stability_crew import StabilityCrew
    StabilityCrew().crew().kickoff(inputs={
        "company_description": VERUM_CONTEXT,
    })


def run_finalize():
    """
    Finalize: check Supabase for founder-approved security audits, then
    write docs, mark Notion Done, and Slack a summary.
    Polls for all approved jobs and processes each one.
    """
    import os
    from supabase import create_client
    from verum.crews.finalize.finalize_crew import FinalizeCrew

    client = create_client(
        os.environ["SUPABASE_URL"],
        os.environ["SUPABASE_SERVICE_ROLE_KEY"],
    )

    result = (
        client.table("agent_jobs")
        .select("*")
        .eq("job_type", "approved")
        .eq("status", "pending")
        .execute()
    )
    jobs = result.data or []

    if not jobs:
        print("No approved jobs waiting. Check Slack — did you run /approve <job_id>?")
        return

    for job in jobs:
        payload = job.get("payload", {})
        context = (
            f"Notion Task ID: {payload.get('notion_task_id', 'unknown')}\n"
            f"{payload.get('implementation_context', 'No context stored.')}"
        )
        print(f"Processing approved job {payload.get('job_id')} …")
        FinalizeCrew().crew().kickoff(inputs={
            "implementation_context": context,
            "company_description": VERUM_CONTEXT,
        })
        client.table("agent_jobs").update({"status": "processed"}).eq("id", job["id"]).execute()
        print(f"Job {payload.get('job_id')} finalized.")


def run_bot():
    """Start the Slack Socket Mode bot (handles intake + approvals)."""
    from verum.bot import run_bot as _run_bot
    _run_bot()


def run_poller():
    """Start the Notion polling loop (auto-dispatches crews on Approved tasks)."""
    from verum.poller import run_poller as _run_poller
    _run_poller()


def run_intake():
    """Manual test: run the Intake Crew from stdin."""
    problem = input("Problem: ")
    from verum.crews.intake.intake_crew import IntakeCrew
    IntakeCrew().crew().kickoff(inputs={
        "problem_description": problem,
        "company_description": VERUM_CONTEXT,
    })


# Legacy entry point — kept for backward compatibility
def run_with_trigger():
    run()


if __name__ == "__main__":
    commands = {"traction": run, "stability": run_stability, "finalize": run_finalize}
    cmd = sys.argv[1] if len(sys.argv) > 1 else "traction"
    if cmd in commands:
        commands[cmd]()
    else:
        print(f"Unknown command '{cmd}'. Use: traction, stability, finalize")
        sys.exit(1)
