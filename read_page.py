"""Step 2: read one Notion page and print it as text."""

import os
import sys

import requests
from dotenv import load_dotenv

NOTION_VERSION = "2026-12-01"


def read_page(page_id: str, token: str) -> str:
    """Return the content of a Notion page as Markdown."""
    response = requests.get(
        f"https://api.notion.com/v1/pages/{page_id}/markdown",
        headers={
            "Authorization": f"Bearer {token}",
            "Notion-Version": NOTION_VERSION,
        },
        timeout=30,
    )
    if not response.ok:
        sys.exit(f"Notion returned {response.status_code}: {response.text}")

    data = response.json()
    if data.get("truncated"):
        print("Warning: the page was too long and has been cut off.", file=sys.stderr)
    return data["markdown"]


def main() -> None:
    load_dotenv()  # reads the values in the .env file
    token = os.getenv("NOTION_TOKEN")
    page_id = os.getenv("NOTION_PAGE_ID")
    if not token or not page_id:
        sys.exit("Add NOTION_TOKEN and NOTION_PAGE_ID to your .env file.")
    print(read_page(page_id, token))


if __name__ == "__main__":
    main()
