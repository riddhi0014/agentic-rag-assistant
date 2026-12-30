"""The Jira tools that the MCP server offers."""

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from project_mcp.config import (
    ConfigError,
    get_jira_email,
    get_jira_project,
    get_jira_site,
    get_jira_token,
)
from project_mcp.jira import api


def register(server: MCPServer) -> None:
    """Add the Jira tools to the server."""

    @server.tool()
    def list_jira_issues() -> list[dict]:
        """List the project's Jira tickets with their status and priority."""
        try:
            return api.list_issues(
                get_jira_site(), get_jira_project(), get_jira_email(), get_jira_token()
            )
        except (ConfigError, api.JiraError) as error:
            raise ToolError(str(error)) from error

    @server.tool()
    def get_jira_issue(key: str) -> str:
        """Read one Jira ticket: status, description and comments.

        Args:
            key: The ticket ID, such as ABC-1.
        """
        try:
            return api.get_issue(
                get_jira_site(),
                get_jira_project(),
                key,
                get_jira_email(),
                get_jira_token(),
            )
        except (ConfigError, api.JiraError) as error:
            raise ToolError(str(error)) from error