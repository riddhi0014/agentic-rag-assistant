"""Talks to the Jira API. Knows nothing about MCP."""

import re

import requests

GATEWAY_URL = "https://api.atlassian.com/ex/jira"
MAX_CHARS = 20000


class JiraError(Exception):
    """Something went wrong while reading from Jira."""


def list_issues(site: str, project: str, email: str, token: str) -> list[dict]:
    """List the tickets of one project, oldest first (up to 50)."""
    data = _get(
        site,
        "/rest/api/3/search/jql",
        email,
        token,
        params={
            "jql": f'project = "{project}" ORDER BY created ASC',
            "fields": "summary,status,issuetype,priority",
            "maxResults": 50,
        },
    )
    return [
        {
            "key": issue["key"],
            "type": _name(issue["fields"].get("issuetype")),
            "status": _name(issue["fields"].get("status")),
            "priority": _name(issue["fields"].get("priority")),
            "title": issue["fields"]["summary"],
        }
        for issue in data.get("issues", [])
    ]


def get_issue(
    site: str, project: str, key: str, email: str, token: str
) -> str:
    """Return one ticket with its description and comments."""
    key = key.strip().upper()
    # Only allow tickets of the configured project, for example FOOD-2.
    if not re.fullmatch(rf"{re.escape(project)}-\d+", key):
        raise JiraError(f"Use a ticket ID of this project, such as {project}-1.")

    data = _get(
        site,
        f"/rest/api/3/issue/{key}",
        email,
        token,
        params={"fields": "summary,status,issuetype,priority,description,comment"},
    )
    fields = data["fields"]
    comments = "\n".join(
        f"- {c['author']['displayName']}: {_text(c['body']).strip()}"
        for c in (fields.get("comment") or {}).get("comments", [])
    )
    return _cut(
        f"Ticket {key}: {fields['summary']}\n"
        f"Type: {_name(fields.get('issuetype'))}\n"
        f"Status: {_name(fields.get('status'))}\n"
        f"Priority: {_name(fields.get('priority'))}\n"
        f"Link: {site}/browse/{key}\n\n"
        f"{_text(fields.get('description')).strip() or '(no description)'}\n\n"
        f"Comments:\n{comments or '(none)'}"
    )


def _name(field: dict | None) -> str:
    return field["name"] if field else "none"


def _text(node: dict | None) -> str:
    """Turn Jira's rich text (a tree of blocks) into plain text."""
    if not node:
        return ""
    kind = node.get("type")
    if kind == "text":
        return node.get("text", "")
    if kind == "hardBreak":
        return "\n"
    if kind in ("mention", "emoji", "status"):
        return node.get("attrs", {}).get("text", "")
    if kind == "inlineCard":
        return node.get("attrs", {}).get("url", "")
    inner = "".join(_text(child) for child in node.get("content", []))
    if kind in ("paragraph", "heading", "codeBlock"):
        return inner + "\n"
    return inner


def _get(site: str, path: str, email: str, token: str, params: dict) -> dict:
    # A token with limited permissions must go through Atlassian's gateway,
    # which identifies your site by its "cloud ID".
    cloud_id = _request(f"{site}/_edge/tenant_info")["cloudId"]
    return _request(
        f"{GATEWAY_URL}/{cloud_id}{path}", auth=(email, token), params=params
    )


def _request(url: str, auth=None, params=None) -> dict:
    try:
        response = requests.get(
            url,
            auth=auth,
            params=params,
            headers={"Accept": "application/json"},
            timeout=30,
        )
    except requests.RequestException as error:
        raise JiraError(f"Could not reach Jira: {error}") from error

    if not response.ok:
        raise JiraError(f"Jira returned {response.status_code}: {response.text[:500]}")
    try:
        return response.json()
    except ValueError as error:
        raise JiraError("Jira did not return data. Check JIRA_SITE.") from error


def _cut(text: str) -> str:
    if len(text) <= MAX_CHARS:
        return text
    return text[:MAX_CHARS] + "\n\n[Warning: too long, the rest was cut off.]"