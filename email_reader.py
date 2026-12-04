from langchain_community.agent_toolkits import GmailToolkit
from langchain_community.tools.gmail.search import GmailSearch


def get_new_emails():
    gmail = GmailToolkit()

    search = GmailSearch(
        api_resource=gmail.api_resource
    )

    result = search.invoke({
        "query": "newer_than:1d"
    })

    return result


if __name__ == "__main__":
    emails = get_new_emails()

    print(f"Found {len(emails)} emails\n")

    for i, email in enumerate(emails, 1):
        print("=" * 60)
        print(f"EMAIL {i}")
        print("=" * 60)

        print("ID:", email.get("id"))
        print("From:", email.get("sender"))
        print("Subject:", email.get("subject"))
        print("Date:", email.get("date"))

        print("\nBody:")
        print(email.get("body", "")[:1000])

        print()
