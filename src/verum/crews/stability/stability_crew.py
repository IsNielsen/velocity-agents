import os
from crewai import Agent, Crew, Process, Task, LLM
from crewai.project import CrewBase, agent, crew, task
from crewai_tools import FileReadTool
from verum.tools.notion_tools import notion_read_tasks, notion_update_status
from verum.tools.github_tools import github_create_pr
from verum.tools.security_tools import http_probe, latency_test
from verum.tools.slack_tools import slack_ask_approval


@CrewBase
class StabilityCrew:
    """CTO plans → Coder builds PR → Tester validates → Disruptor audits + asks approval."""

    _ollama_host = os.getenv("OLLAMA_HOST", "127.0.0.1")

    gemini = LLM(
        model="gemini/gemini-2.5-flash",
        api_key=os.getenv("GEMINI_API_KEY"),
    )
    qwen_coder = LLM(
        model="ollama/qwen2.5-coder:7b",
        base_url=f"http://{_ollama_host}:11434",
    )
    gemma4 = LLM(
        model="ollama/gemma4:latest",
        base_url=f"http://{_ollama_host}:11435",
    )

    @agent
    def cto_stability(self) -> Agent:
        return Agent(
            config=self.agents_config["cto_stability"],  # type: ignore[index]
            llm=self.gemma4,
            tools=[notion_read_tasks, notion_update_status],

            verbose=True,
        )

    @agent
    def coder(self) -> Agent:
        return Agent(
            config=self.agents_config["coder"],  # type: ignore[index]
            llm=self.qwen_coder,
            tools=[FileReadTool(), github_create_pr],
            verbose=True,
        )

    @agent
    def tester(self) -> Agent:
        return Agent(
            config=self.agents_config["tester"],  # type: ignore[index]
            llm=self.gemma4,
            tools=[http_probe, latency_test],
            verbose=True,
        )

    @agent
    def disruptor(self) -> Agent:
        return Agent(
            config=self.agents_config["disruptor"],  # type: ignore[index]
            llm=self.gemma4,
            tools=[http_probe, slack_ask_approval, notion_update_status],

            verbose=True,
        )

    @task
    def cto_plan_task(self) -> Task:
        return Task(
            config=self.tasks_config["cto_plan_task"],  # type: ignore[index]
            output_file="output/stability_plan.md",
        )

    @task
    def coder_implement_task(self) -> Task:
        return Task(
            config=self.tasks_config["coder_implement_task"],  # type: ignore[index]
            context=[self.cto_plan_task()],
        )

    @task
    def tester_validate_task(self) -> Task:
        return Task(
            config=self.tasks_config["tester_validate_task"],  # type: ignore[index]
            context=[self.coder_implement_task()],
        )

    @task
    def disruptor_audit_task(self) -> Task:
        return Task(
            config=self.tasks_config["disruptor_audit_task"],  # type: ignore[index]
            context=[self.cto_plan_task(), self.coder_implement_task(), self.tester_validate_task()],
            output_file="output/security_audit.md",
        )

    @crew
    def crew(self) -> Crew:
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
            verbose=True,
        )
