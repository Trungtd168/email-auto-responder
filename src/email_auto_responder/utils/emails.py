import os

from langchain_community.agent_toolkits import GmailToolkit
from langchain_community.tools.gmail.search import GmailSearch

from ..types import Email

from email.header import decode_header, make_header
from email.utils import parseaddr


def decode_email_header(value: str) -> str:
    try:
        return str(make_header(decode_header(value)))
    except (LookupError, UnicodeDecodeError):
        return value


def clean_sender(value: str) -> str:
    decoded = decode_email_header(value)
    # Remove folded header/newline
    decoded = " ".join(decoded.split())
    name, address = parseaddr(decoded)
    if name and address:
        return f"{name} <{address}>"
    if address:
        return address
    return decoded

def check_email(checked_emails_ids: set[str],) -> tuple[list[Email], set[str]]:
    print("# Checking for new emails")

    gmail = GmailToolkit()
    search = GmailSearch(api_resource=gmail.api_resource)
    emails = search.invoke(
        {
            "query": "in:inbox newer_than:1d"
        }
    )

    new_emails: list[Email] = []
    checked_thread_ids: set[str] = set()

    for email in emails:
        if email["id"] in checked_emails_ids:
            continue
        if email["threadId"] in checked_thread_ids:
            continue
        if os.environ["MY_EMAIL"] in email["sender"]:
            continue
        checked_thread_ids.add(email["threadId"])

        new_emails.append(
            Email(
                id=email["id"],
                threadId=email["threadId"],
                snippet=email["snippet"],
                sender=clean_sender(email["sender"]),
            )
        )

    checked_emails_ids.update(
        email["id"]
        for email in emails
    )

    return (new_emails, checked_emails_ids)


def format_emails(emails: list[Email],) -> str:

    emails_string = []
    for email in emails:
        arr = [
            f"ID: {email.id}",
            f"Thread ID: {email.threadId}",
            f"Snippet: {email.snippet}",
            f"From: {email.sender}",
            "--------",
        ]
        emails_string.append("\n".join(arr))

    return "\n".join(emails_string)