"""The only place that fetches secrets and settings."""

import os

from dotenv import load_dotenv

load_dotenv()  # reads the values in the .env file


class ConfigError(Exception):
    """A required setting is missing."""


def get_notion_token() -> str:
    """Return the Notion token.

    Today it comes from .env. Later, this can look up the signed-in user's token.
    """
    token = os.getenv("NOTION_TOKEN")
    if not token:
        raise ConfigError("NOTION_TOKEN is missing from your .env file.")
    return token