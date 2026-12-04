import base64
import html
import json
import re

from email import policy
from email.message import EmailMessage
from email.parser import BytesParser
from typing import Type

from crewai.tools import BaseTool
from langchain_community.agent_toolkits import GmailToolkit
from pydantic import BaseModel, Field


class GetGmailThreadInput(BaseModel):
    thread_id: str = Field(
        description="The exact Gmail thread ID."
    )


def parse_raw_message(raw_data: str) -> EmailMessage:
    padded_data = raw_data + "=" * (-len(raw_data) % 4)
    decoded_data = base64.urlsafe_b64decode(padded_data)

    return BytesParser(
        policy=policy.default
    ).parsebytes(decoded_data)


def extract_body(message: EmailMessage) -> str:
    body_part = message.get_body(
        preferencelist=("plain", "html")
    )

    if body_part is None:
        return ""

    body = body_part.get_content()

    if body_part.get_content_type() == "text/html":
        body = re.sub(
            r"(?is)<(script|style).*?>.*?</\1>",
            " ",
            body,
        )

        body = html.unescape(
            re.sub(
                r"<[^>]+>",
                " ",
                body,
            )
        )

    return re.sub(
        r"\s+",
        " ",
        body,
    ).strip()


class GetGmailThreadTool(BaseTool):
    name: str = "gmail_get_thread"

    description: str = (
        "Retrieve all messages and their content from "
        "a Gmail thread using its exact thread ID."
    )

    args_schema: Type[BaseModel] = GetGmailThreadInput

    def _run(self, thread_id: str) -> str:
        gmail = GmailToolkit()
        resource = gmail.api_resource

        thread = (
            resource.users()
            .threads()
            .get(
                userId="me",
                id=thread_id,
                format="minimal",
            )
            .execute()
        )

        messages: list[dict] = []

        for message_data in thread.get("messages", []):
            raw_message = (
                resource.users()
                .messages()
                .get(
                    userId="me",
                    id=message_data["id"],
                    format="raw",
                )
                .execute()
            )

            message = parse_raw_message(
                raw_message["raw"]
            )

            messages.append(
                {
                    "id": message_data["id"],
                    "labels": raw_message.get(
                        "labelIds",
                        [],
                    ),
                    "from": str(
                        message.get("From", "")
                    ),
                    "to": str(
                        message.get("To", "")
                    ),
                    "subject": str(
                        message.get("Subject", "")
                    ),
                    "date": str(
                        message.get("Date", "")
                    ),
                    "body": extract_body(message),
                }
            )

        return json.dumps(
            {
                "thread_id": thread_id,
                "messages": messages,
            },
            ensure_ascii=False,
            separators=(",", ":"),
        )