from itertools import batched
from uuid import uuid4

from dotenv import load_dotenv

load_dotenv()

from crewai.flow.flow import Flow, listen, start
from pydantic import BaseModel, Field

from .crews.email_filter_crew.email_filter_crew import EmailFilterCrew
from .tools.get_gmail_thread import GetGmailThreadTool
from .types import Email
from .utils.emails import check_email, format_emails


BATCH_SIZE = 10


class AutoResponderState(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    emails: list[Email] = Field(default_factory=list)
    checked_emails_ids: set[str] = Field(default_factory=set)


class EmailAutoResponderFlow(Flow[AutoResponderState]):
    initial_state = AutoResponderState

    @start()
    def fetch_new_emails(self):
        print("Checking for new emails...")
        self.state.emails, self.state.checked_emails_ids = (check_email(self.state.checked_emails_ids))

    @listen(fetch_new_emails)
    def process_emails(self):
        if not self.state.emails:
            print("No new emails.")
            return

        print(f"Processing {len(self.state.emails)} candidate email(s)...")
        pipeline = EmailFilterCrew()
        selected_ids = []
        for batch in batched(self.state.emails, BATCH_SIZE):
            batch = list(batch)
            result = pipeline.filter_crew().kickoff(inputs={"emails": format_emails(batch)})
            batch_ids = {email.id for email in batch}
            selected_ids.extend(
                decision.email_id
                for decision in result.pydantic.decisions
                if decision.is_human
                and decision.email_id in batch_ids
            )

        print(f"Agent 1 selected {len(selected_ids)} email(s).")
        emails_by_id = {
            email.id: email
            for email in self.state.emails
        }

        thread_tool = GetGmailThreadTool()

        for email_id in selected_ids:
            email = emails_by_id[email_id]
            print(f"\nProcessing email: {email.id}")
            # Python bắt buộc lấy full thread
            full_thread = thread_tool.run(thread_id=email.threadId)

            # Agent 2
            decision = (
                pipeline
                .decision_crew()
                .kickoff(
                    inputs={
                        "email_id": email.id,
                        "thread_id": email.threadId,
                        "thread": full_thread,
                    }
                )
                .pydantic
            )
            print(f"should_reply = {decision.should_reply}")
            if not decision.should_reply:
                continue

            # Agent 3 tự tạo Gmail draft
            pipeline.draft_crew().kickoff(
                inputs={
                    "email_id": email.id,
                    "thread_id": email.threadId,
                    "sender": email.sender,
                    "thread": full_thread,
                }
            )
        self.state.emails.clear()
        print("\nEmail processing complete.")


def kickoff():
    EmailAutoResponderFlow().kickoff()


if __name__ == "__main__":
    kickoff()