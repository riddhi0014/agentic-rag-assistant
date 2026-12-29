"""The app's MCP client: one connection to the MCP server."""

import sys
from contextlib import asynccontextmanager

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


@asynccontextmanager
async def connect():
    """Start the MCP server and give back a ready-to-use session."""
    server = StdioServerParameters(
        command=sys.executable, args=["-m", "project_mcp.server"]
    )
    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            yield session