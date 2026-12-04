import os

from dotenv import load_dotenv
from email_reader import get_new_emails

load_dotenv()


IGNORE_SENDERS = [
    "no-reply@accounts.google.com",
    "facebookmail.com",
    "linkedin.com",
    "quora.com",
    "medium.com",
    "vtmarkets.com",
]

IGNORE_SUBJECT_KEYWORDS = [
    "notification",
    "digest",
    "unsubscribe",
    "verification",
    "xác minh",
    "security",
    "2 bước",
]


def should_reply(email):
    sender = email.get("sender", "").lower()
    subject = email.get("subject", "").lower()

    # Không trả lời email của chính mình
    my_email = os.getenv("MY_EMAIL", "").strip().lower()
    if my_email and my_email in sender:
        return False

    # Không trả lời các sender tự động
    for domain in IGNORE_SENDERS:
        if domain in sender:
            return False

    # Không trả lời email notification / security / digest
    for keyword in IGNORE_SUBJECT_KEYWORDS:
        if keyword in subject:
            return False

    return True


if __name__ == "__main__":
    emails = get_new_emails()

    print(f"Found {len(emails)} emails\n")

    for email in emails:
        if should_reply(email):
            print("✅ SHOULD REPLY")
            print("From:", email.get("sender"))
            print("Subject:", email.get("subject"))
            print("Body:")
            print(email.get("body", ""))
            print()
        else:
            print("❌ IGNORE")
            print("From:", email.get("sender"))
            print("Subject:", email.get("subject"))
            print()
