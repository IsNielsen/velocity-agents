import os
import requests
from crewai import Agent, Crew, Process, Task, LLM
from crewai.project import CrewBase, agent, crew, task
from crewai.tools import tool


@tool("slack_notifier")
def slack_notifier(content: str) -> str:
    """Sends a message to the founder's Slack channel regarding Verum strategy."""
    url = os.getenv('SLACK_WEBHOOK_URL')
    payload = {"text": content}
    response = requests.post(url, json=payload)
    if response.status_code == 200:
        return "Message sent successfully to Slack."
    else:
        return f"Failed to send message: {response.text}"


def _windows_host_ip() -> str:
    """Return the Windows host IP reachable from WSL2."""
    host = os.getenv("OLLAMA_HOST")
    if host:
        return host
    try:
        with open("/etc/resolv.conf") as f:
            for line in f:
                if line.startswith("nameserver"):
                    return line.split()[1].strip()
    except OSError:
        pass
    return "127.0.0.1"


@CrewBase
class LatestAiDevelopment():
    # Both agents use gemma4:latest on the Windows host (port 11435)
    _ollama_base_url = f"http://{_windows_host_ip()}:11435"

    gemini_llm = LLM(
        model="ollama/gemma4:latest",
        base_url=_ollama_base_url,
    )

    cto_llm = LLM(
        model="ollama/gemma4:latest",
        base_url=_ollama_base_url,
    )

    @agent
    def cro(self) -> Agent:
        return Agent(
            config=self.agents_config['cro'],  # type: ignore[index]
            llm=self.gemini_llm,
            inject_date=True,
            verbose=True
        )

    @agent
    def cto(self) -> Agent:
        return Agent(
            config=self.agents_config['cto'],  # type: ignore[index]
            llm=self.cto_llm,
            tools=[slack_notifier],
            verbose=True
        )

    @task
    def sales_research_task(self) -> Task:
        return Task(
            config=self.tasks_config['sales_research_task'],  # type: ignore[index]
            agent=self.cro()
        )

    @task
    def slack_strategy_task(self) -> Task:
        return Task(
            config=self.tasks_config['slack_strategy_task'],  # type: ignore[index]
            agent=self.cto()
        )

    @crew
    def crew(self) -> Crew:
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
            verbose=True
        )
