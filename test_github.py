"""Test the GitHub tools: list issues and pull requests, then read the first PR."""

import asyncio

from agent.mcp_client import connect


async def main() -> None:
    async with connect() as session:
        listed = await session.call_tool("list_github_items", {})
        if listed.is_error:
            print(listed.content[0].text)
            return

        items = listed.structured_content["result"]
        for item in items:
            print(f"#{item['number']} {item['type']} ({item['state']}): {item['title']}")

        pulls = [item for item in items if item["type"] == "pull request"]
        if pulls:
            result = await session.call_tool(
                "get_github_pull_request", {"number": pulls[0]["number"]}
            )
            print("\n" + result.content[0].text)


if __name__ == "__main__":
    asyncio.run(main())