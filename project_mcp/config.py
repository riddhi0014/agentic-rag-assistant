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
    return _require("NOTION_TOKEN")


def get_github_token() -> str:
    """Return the read-only GitHub token."""
    return _require("GITHUB_TOKEN")


def get_github_repo() -> str:
    """Return the project's repository, written as owner/name."""
    return _require("GITHUB_REPO")


def get_jira_site() -> str:
    """Return the Jira site address, such as https://name.atlassian.net."""
    address = _require("JIRA_SITE").strip()
    # Keep only the start of the address, in case a full page link was pasted.
    return "https://" + address.removeprefix("https://").split("/")[0]


def get_jira_email() -> str:
    """Return the email of the Atlassian account that owns the token."""
    return _require("JIRA_EMAIL")


def get_jira_token() -> str:
    """Return the read-only Jira token."""
    return _require("JIRA_API_TOKEN")


def get_jira_project() -> str:
    """Return the key of the project's Jira project, such as ABC."""
    return _require("JIRA_PROJECT_KEY").strip().upper()


def get_memory_db_password() -> str:
    """Return the password of the long-term memory database."""
    return _require("MEMORY_DB_PASSWORD")


def get_user_id() -> str:
    """Return who is using the app. Later this will be the signed-in user."""
    return os.getenv("USER_ID", "local-user")


def get_project_id() -> str:
    """Return the project that memories belong to."""
    return os.getenv("PROJECT_ID", "foodly")


def get_gemini_api_key() -> str:
    """Return the key for the Gemini AI model."""
    return _require("GEMINI_API_KEY")


def get_gemini_model() -> str:
    """Return the model name. It can be changed in .env without editing code."""
    return os.getenv("GEMINI_MODEL", "gemini-3.5-flash")


def _require(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise ConfigError(f"{name} is missing from your .env file.")
    return value