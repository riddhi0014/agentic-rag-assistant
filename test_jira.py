"""Test the Jira tools: list the tickets, then read the second one."""

import asyncio

from agent.mcp_client import connect


async def main() -> None:
    async with connect() as session:
        listed = await session.call_tool("list_jira_issues", {})
        if listed.is_error:
            print(listed.content[0].text)
            return

        issues = listed.structured_content["result"]
        for issue in issues:
            print(f"{issue['key']} {issue['type']} ({issue['status']}): {issue['title']}")

        if len(issues) > 1:
            result = await session.call_tool(
                "get_jira_issue", {"key": issues[1]["key"]}
            )
            print("\n" + result.content[0].text)


if __name__ == "__main__":
    asyncio.run(main())