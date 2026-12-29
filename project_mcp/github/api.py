"""Talks to the GitHub API. Knows nothing about MCP."""

import requests

API_URL = "https://api.github.com"
API_VERSION = "2026-03-10"
MAX_CHARS = 20000


class GitHubError(Exception):
    """Something went wrong while reading from GitHub."""


def list_items(repo: str, token: str) -> list[dict]:
    """List the issues and pull requests of a repository, newest first (up to 30)."""
    items = _get(f"/repos/{repo}/issues?state=all&per_page=30", token).json()
    return [
        {
            "number": item["number"],
            "type": "pull request" if "pull_request" in item else "issue",
            "title": item["title"],
            "state": item["state"],
        }
        for item in items
    ]


def get_issue(repo: str, number: int, token: str) -> str:
    """Return one issue with its description and comments."""
    issue = _get(f"/repos/{repo}/issues/{number}", token).json()
    return _cut(
        f"Issue #{number}: {issue['title']}\n"
        f"State: {issue['state']}\n"
        f"Link: {issue['html_url']}\n\n"
        f"{issue['body'] or '(no description)'}\n\n"
        f"Comments:\n{_comments(repo, number, token)}"
    )


def get_pull_request(repo: str, number: int, token: str) -> str:
    """Return one pull request with its status, comments and code changes."""
    pr = _get(f"/repos/{repo}/pulls/{number}", token).json()
    files = _get(f"/repos/{repo}/pulls/{number}/files?per_page=30", token).json()
    changes = "\n\n".join(
        f"File: {f['filename']} ({f['status']})\n{f.get('patch', '(no text changes shown)')}"
        for f in files
    )
    return _cut(
        f"Pull request #{number}: {pr['title']}\n"
        f"State: {pr['state']}, merged: {'yes' if pr['merged_at'] else 'no'}\n"
        f"Branch: {pr['head']['ref']} into {pr['base']['ref']}\n"
        f"Link: {pr['html_url']}\n\n"
        f"{pr['body'] or '(no description)'}\n\n"
        f"Comments:\n{_comments(repo, number, token)}\n\n"
        f"Changes:\n{changes}"
    )


def get_file(repo: str, path: str, token: str, ref: str = "") -> str:
    """Return the text of one file. ref is a branch name; empty means the default."""
    response = _get(
        f"/repos/{repo}/contents/{path}",
        token,
        accept="application/vnd.github.raw+json",
        params={"ref": ref} if ref else None,
    )
    return _cut(response.text)


def _comments(repo: str, number: int, token: str) -> str:
    comments = _get(f"/repos/{repo}/issues/{number}/comments?per_page=30", token).json()
    # Skip automated bot comments: they are often long and drown out the team's.
    return "\n".join(
        f"- {c['user']['login']}: {c['body']}"
        for c in comments
        if c["user"]["type"] != "Bot"
    ) or "(none)"


def _get(path: str, token: str, accept="application/vnd.github+json", params=None):
    try:
        response = requests.get(
            API_URL + path,
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": accept,
                "X-GitHub-Api-Version": API_VERSION,
            },
            params=params,
            timeout=30,
        )
    except requests.RequestException as error:
        raise GitHubError(f"Could not reach GitHub: {error}") from error

    if not response.ok:
        raise GitHubError(f"GitHub returned {response.status_code}: {response.text}")
    return response


def _cut(text: str) -> str:
    if len(text) <= MAX_CHARS:
        return text
    return text[:MAX_CHARS] + "\n\n[Warning: too long, the rest was cut off.]"