"""The Notion tools that the MCP server offers."""

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from project_mcp.config import ConfigError, get_notion_token
from project_mcp.notion.api import NotionError, read_page, search_pages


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

    @server.tool()
    def search_notion(query: str = "") -> list[dict[str, str]]:
        """Find pages in the connected Notion workspace by their title.

        Returns each match's title and page_id. Use read_notion_page with a
        page_id to get the content. This does not search the text inside pages.

        Args:
            query: A word from the page title. Leave empty to list pages.
        """
        try:
            return search_pages(query, get_notion_token())
        except (ConfigError, NotionError) as error:
            raise ToolError(str(error)) from error