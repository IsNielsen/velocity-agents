import os
from crewai import Agent, Crew, Process, Task, LLM
from crewai.project import CrewBase, agent, crew, task
from verum.tools.slack_tools import slack_notifier
from verum.tools.notion_tools import notion_add_task, notion_update_status


@CrewBase
class TractionCrew:
    """CRO finds leads, CTO picks top 2 and Slacks them + backfills Notion."""

    _ollama_host = os.getenv("OLLAMA_HOST", "127.0.0.1")

    gemma4 = LLM(
        model="ollama/gemma4:latest",
        base_url=f"http://{_ollama_host}:11435",
    )

    @agent
    def cro(self) -> Agent:
        return Agent(
            config=self.agents_config["cro"],  # type: ignore[index]
            llm=self.gemma4,
            inject_date=True,
            verbose=True,
        )

    @agent
    def cto_traction(self) -> Agent:
        return Agent(
            config=self.agents_config["cto_traction"],  # type: ignore[index]
            llm=self.gemma4,
            tools=[slack_notifier, notion_add_task, notion_update_status],
            verbose=True,
        )

    @task
    def sales_research_task(self) -> Task:
        return Task(
            config=self.tasks_config["sales_research_task"],  # type: ignore[index]
            output_file="output/traction_leads.md",
        )

    @task
    def slack_strategy_task(self) -> Task:
        return Task(
            config=self.tasks_config["slack_strategy_task"],  # type: ignore[index]
            context=[self.sales_research_task()],
        )

    @crew
    def crew(self) -> Crew:
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
            verbose=True,
        )
