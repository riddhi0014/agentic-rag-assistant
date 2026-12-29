"""The Notion tools that the MCP server offers."""

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from project_mcp.config import ConfigError, get_notion_token
from project_mcp.notion.api import NotionError, read_page


def register(server: MCPServer) -> None:
    """Add the Notion tools to the server."""

    @server.tool()
    def read_notion_page(page_id: str) -> str:
        """Read one page from the connected Notion workspace, as Markdown.

        Args:
            page_id: The ID of the Notion page to read.
        """
        try:
            return read_page(page_id, get_notion_token())
        except (ConfigError, NotionError) as error:
            raise ToolError(str(error)) from error