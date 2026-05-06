import os
from crewai import Agent, Crew, Process, Task, LLM
from crewai.project import CrewBase, agent, crew, task
from verum.tools.docs_tools import write_docs, read_docs
from verum.tools.notion_tools import notion_update_status
from verum.tools.slack_tools import slack_notifier


@CrewBase
class FinalizeCrew:
    """Write docs, mark Notion Done, Slack the founder a summary."""

    gemma4 = LLM(
        model="ollama/gemma4:latest",
        base_url="http://127.0.0.1:11435",
    )

    @agent
    def docs_agent(self) -> Agent:
        return Agent(
            config=self.agents_config["docs_agent"],  # type: ignore[index]
            llm=self.gemma4,
            tools=[write_docs, read_docs, notion_update_status, slack_notifier],
            verbose=True,
        )

    @task
    def write_docs_task(self) -> Task:
        return Task(
            config=self.tasks_config["write_docs_task"],  # type: ignore[index]
        )

    @crew
    def crew(self) -> Crew:
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
            verbose=True,
        )
