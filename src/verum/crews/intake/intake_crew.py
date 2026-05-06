from crewai import Agent, Crew, Process, Task, LLM
from crewai.project import CrewBase, agent, crew, task

from verum.tools.notion_tools import notion_add_task_typed


@CrewBase
class IntakeCrew:
    """Classify a problem description and create typed Notion tasks."""

    gemma4 = LLM(
        model="ollama/gemma4:latest",
        base_url="http://127.0.0.1:11435",
    )

    @agent
    def intake_analyst(self) -> Agent:
        return Agent(
            config=self.agents_config["intake_analyst"],  # type: ignore[index]
            llm=self.gemma4,
            tools=[notion_add_task_typed],

            verbose=True,
        )

    @task
    def intake_task(self) -> Task:
        return Task(
            config=self.tasks_config["intake_task"],  # type: ignore[index]
            output_file="output/intake_result.md",
        )

    @crew
    def crew(self) -> Crew:
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
            verbose=True,
        )
