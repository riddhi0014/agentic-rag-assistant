"""Test the MCP server: search Notion, then read the first match.

Usage: python test_mcp.py Meeting
"""

import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main() -> None:
    query = sys.argv[1] if len(sys.argv) > 1 else ""

    # Start our server as a separate process, using this same Python.
    server = StdioServerParameters(
        command=sys.executable, args=["-m", "project_mcp.server"]
    )

    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            print("Tools found:", [tool.name for tool in tools.tools])

            search = await session.call_tool("search_notion", {"query": query})
            if search.is_error:
                print(search.content[0].text)
                return

            pages = search.structured_content["result"]
            if not pages:
                print(f"No page titles match '{query}'.")
                return

            print("\nMatching pages:")
            for page in pages:
                print(f"  {page['title']}  ({page['page_id']})")

            first = pages[0]
            print(f"\nReading: {first['title']}\n")
            result = await session.call_tool(
                "read_notion_page", {"page_id": first["page_id"]}
            )
            for block in result.content:
                print(block.text)


if __name__ == "__main__":
    asyncio.run(main())