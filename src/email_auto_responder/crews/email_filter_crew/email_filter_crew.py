from crewai import Agent, Crew, LLM, Process, Task
from crewai.project import CrewBase, agent, task

from email_auto_responder.tools.create_draft import CreateDraftTool
from email_auto_responder.types import EmailFilterDecisionList, EmailDecision

@CrewBase
class EmailFilterCrew:

    agents_config = "config/agents.yaml"
    tasks_config = "config/tasks.yaml"

    llm = LLM(
        model="ollama/qwen2.5:7b",
        base_url="http://localhost:11434",
        temperature=0,
    )


    @agent # Agent1
    def email_filter_agent(self) -> Agent:
        return Agent(
            config=self.agents_config["email_filter_agent"],
            llm=self.llm,
            verbose=True,
        )


    @agent # Agent2
    def email_action_agent(self) -> Agent:
        return Agent(
            config=self.agents_config["email_action_agent"],
            llm=self.llm,
            verbose=True,
        )


    @agent # Agent3
    def email_response_writer(self) -> Agent:
        return Agent(
            config=self.agents_config["email_response_writer"],
            llm=self.llm,
            tools=[CreateDraftTool()],
            verbose=True,
        )


    @task
    def filter_emails_task(self) -> Task:
        return Task(config=self.tasks_config["filter_emails_task"], output_pydantic=EmailFilterDecisionList)


    @task
    def action_required_emails_task(self) -> Task:
        return Task(config=self.tasks_config["action_required_emails_task"], output_pydantic=EmailDecision)


    @task
    def draft_responses_task(self) -> Task:
        return Task(config=self.tasks_config["draft_responses_task"])


    def filter_crew(self) -> Crew:
           return Crew(
                agents=[self.email_filter_agent()],
                tasks=[self.filter_emails_task()],
                process=Process.sequential,
                verbose=True,
            )


    def decision_crew(self) -> Crew:
        return Crew(
            agents=[self.email_action_agent()],
            tasks=[self.action_required_emails_task()],
            process=Process.sequential,
            verbose=True,
        )


    def draft_crew(self) -> Crew:
        return Crew(
            agents=[self.email_response_writer()],
            tasks=[self.draft_responses_task()],
            process=Process.sequential,
            verbose=True,
        )