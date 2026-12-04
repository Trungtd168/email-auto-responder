from typing import Type

from crewai.tools import BaseTool
from langchain_community.agent_toolkits import GmailToolkit
from langchain_community.tools.gmail.create_draft import GmailCreateDraft
from pydantic import BaseModel, Field


class CreateDraftToolSchema(BaseModel):
    email: str = Field(description="Recipient email address")
    subject: str = Field(description="Email subject")
    message: str = Field(description="Email body")

class CreateDraftTool(BaseTool):
    name: str = "create_gmail_draft"
    description: str = "Create a Gmail draft."
    args_schema: Type[BaseModel] = CreateDraftToolSchema

    def _run(self, email: str, subject: str, message: str,) -> str:
        gmail = GmailToolkit()
        create_draft = GmailCreateDraft(api_resource=gmail.api_resource)
        result = create_draft.invoke(
            {
                "to": [email],
                "subject": subject,
                "message": message,
            }
        )
        return f"Draft created: {result}"