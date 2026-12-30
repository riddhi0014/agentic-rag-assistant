"""Entry point of the MCP server."""

from mcp.server import MCPServer

from project_mcp.github import tools as github_tools
from project_mcp.jira import tools as jira_tools
from project_mcp.notion import tools as notion_tools

server = MCPServer("project-assistant")
notion_tools.register(server)
github_tools.register(server)
jira_tools.register(server)

if __name__ == "__main__":
    server.run()  # uses stdio by default
