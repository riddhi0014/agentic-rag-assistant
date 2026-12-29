"""The GitHub tools that the MCP server offers."""

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from project_mcp.config import ConfigError, get_github_repo, get_github_token
from project_mcp.github import api


def register(server: MCPServer) -> None:
    """Add the GitHub tools to the server."""

    def run(function, *args):
        try:
            return function(get_github_repo(), *args)
        except (ConfigError, api.GitHubError) as error:
            raise ToolError(str(error)) from error

    def token() -> str:
        try:
            return get_github_token()
        except ConfigError as error:
            raise ToolError(str(error)) from error

    @server.tool()
    def list_github_items() -> list[dict]:
        """List the issues and pull requests of the project's GitHub repository."""
        return run(api.list_items, token())

    @server.tool()
    def get_github_issue(number: int) -> str:
        """Read one GitHub issue, including its comments.

        Args:
            number: The issue number.
        """
        return run(api.get_issue, number, token())

    @server.tool()
    def get_github_pull_request(number: int) -> str:
        """Read one GitHub pull request: status, merged or not, and code changes.

        Args:
            number: The pull request number.
        """
        return run(api.get_pull_request, number, token())

    @server.tool()
    def get_github_file(path: str, branch: str = "") -> str:
        """Read one file from the project's GitHub repository.

        Args:
            path: The file path, for example src/app.js.
            branch: The branch to read from. Empty means the main branch.
        """
        return run(api.get_file, path, token(), branch)