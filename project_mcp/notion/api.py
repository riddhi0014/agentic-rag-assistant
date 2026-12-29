"""Talks to the Notion API. Knows nothing about MCP."""

import uuid

import requests

NOTION_VERSION = "2026-12-01"


class NotionError(Exception):
    """Something went wrong while reading from Notion."""


def read_page(page_id: str, token: str) -> str:
    """Return the content of a Notion page as Markdown."""
    try:
        page_id = str(uuid.UUID(page_id))
    except ValueError:
        raise NotionError(f"'{page_id}' is not a valid Notion page ID.") from None

    try:
        response = requests.get(
            f"https://api.notion.com/v1/pages/{page_id}/markdown",
            headers={
                "Authorization": f"Bearer {token}",
                "Notion-Version": NOTION_VERSION,
            },
            timeout=30,
        )
    except requests.RequestException as error:
        raise NotionError(f"Could not reach Notion: {error}") from error

    if not response.ok:
        raise NotionError(f"Notion returned {response.status_code}: {response.text}")

    data = response.json()
    markdown = data["markdown"]
    if data.get("truncated"):
        markdown += "\n\n[Warning: the page was too long and has been cut off.]"
    return markdown