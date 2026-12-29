"""Quick check: what tools does our MCP client discover?"""

import asyncio

from agent.mcp_client import connect


async def main() -> None:
    async with connect() as session:
        response = await session.list_tools()
        for tool in response.tools:
            print(f"Tool: {tool.name}")
            print(f"  What it does: {tool.description.splitlines()[0]}")
            print(f"  Inputs: {list(tool.input_schema['properties'])}")


if __name__ == "__main__":
    asyncio.run(main())