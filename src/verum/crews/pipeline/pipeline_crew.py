import os
from crewai import Agent, Task, Crew, Process, LLM
from crewai_tools import FileReadTool
from crewai.project import CrewBase, agent, task, crew

from verum.tools.github_tools import github_commit_files, github_create_pr, github_read_diff
from verum.tools.slack_tools import slack_notifier
from verum.tools.notion_tools import notion_read_tasks, notion_update_status, notion_add_task_typed
from verum.tools.docs_tools import write_docs, read_docs


def _llm() -> LLM:
    return LLM(
        model=f"ollama/{os.getenv('OLLAMA_MODEL', 'qwen2.5-coder:14b')}",
        base_url=os.getenv("OLLAMA_HOST", "http://localhost:11434"),
    )


@CrewBase
class PipelineCrew:
    """
    Four-agent sequential pipeline:
      1. Planner  — breaks request into Notion tasks
      2. Coder    — implements the tasks, commits to a branch
      3. Reviewer — reviews the diff, opens a GitHub PR
      4. Docs     — triggered separately after PR merge (see pr_watcher.py)
    """

    agents_config = "config/agents.yaml"
    tasks_config = "config/tasks.yaml"

    # ── Agents ──────────────────────────────────────────────────────────────

    @agent
    def planner(self) -> Agent:
        return Agent(
            config=self.agents_config["planner"],  # type: ignore[index]
            llm=_llm(),
            tools=[notion_add_task_typed, slack_notifier],
            verbose=True,
        )

    @agent
    def coder(self) -> Agent:
        return Agent(
            config=self.agents_config["coder"],  # type: ignore[index]
            llm=_llm(),
            tools=[FileReadTool(), notion_read_tasks, notion_update_status, github_commit_files],
            verbose=True,
        )

    @agent
    def reviewer(self) -> Agent:
        return Agent(
            config=self.agents_config["reviewer"],  # type: ignore[index]
            llm=_llm(),
            tools=[github_read_diff, github_create_pr, slack_notifier],
            verbose=True,
        )

    @agent
    def docs_agent(self) -> Agent:
        return Agent(
            config=self.agents_config["docs_agent"],  # type: ignore[index]
            llm=_llm(),
            tools=[github_read_diff, write_docs, read_docs, notion_update_status, slack_notifier],
            verbose=True,
        )

    # ── Tasks ───────────────────────────────────────────────────────────────

    @task
    def plan_task(self) -> Task:
        return Task(
            config=self.tasks_config["plan_task"],  # type: ignore[index]
        )

    @task
    def code_task(self) -> Task:
        return Task(
            config=self.tasks_config["code_task"],  # type: ignore[index]
            context=[self.plan_task()],
        )

    @task
    def review_task(self) -> Task:
        return Task(
            config=self.tasks_config["review_task"],  # type: ignore[index]
            context=[self.code_task()],
        )

    @task
    def docs_task(self) -> Task:
        return Task(
            config=self.tasks_config["docs_task"],  # type: ignore[index]
        )

    # ── Crews ───────────────────────────────────────────────────────────────

    @crew
    def crew(self) -> Crew:
        """Main pipeline: Planner → Coder → Reviewer."""
        return Crew(
            agents=[self.planner(), self.coder(), self.reviewer()],
            tasks=[self.plan_task(), self.code_task(), self.review_task()],
            process=Process.sequential,
            verbose=True,
        )

    def docs_crew(self) -> Crew:
        """Docs-only crew, triggered after a PR is merged."""
        return Crew(
            agents=[self.docs_agent()],
            tasks=[self.docs_task()],
            process=Process.sequential,
            verbose=True,
        )
