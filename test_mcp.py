"""Test the MCP server: list its tools, then call read_notion_page."""

import asyncio
import os
import sys

from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main() -> None:
    load_dotenv()
    page_id = os.getenv("NOTION_PAGE_ID")
    if not page_id:
        sys.exit("NOTION_PAGE_ID is missing from your .env file.")

    # Start our server as a separate process, using this same Python.
    server = StdioServerParameters(
        command=sys.executable, args=["-m", "project_mcp.server"]
    )

    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            print("Tools found:", [tool.name for tool in tools.tools])

            result = await session.call_tool("read_notion_page", {"page_id": page_id})
            print("Failed:" if result.is_error else "Result:")
            for block in result.content:
                print(block.text)


if __name__ == "__main__":
    asyncio.run(main())