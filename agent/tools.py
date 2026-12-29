"""Turns the tools found through MCP into tools LangGraph can use."""

from langchain_core.tools import StructuredTool, ToolException
from mcp import ClientSession


async def load_tools(session: ClientSession) -> list[StructuredTool]:
    """Ask the MCP server for its tools and wrap each one."""
    response = await session.list_tools()
    return [_wrap(session, tool) for tool in response.tools]


def _wrap(session: ClientSession, tool) -> StructuredTool:
    async def call(**arguments) -> str:
        result = await session.call_tool(tool.name, arguments)
        text = "\n".join(b.text for b in result.content if b.type == "text")
        if result.is_error:
            raise ToolException(text)
        return text or "No results."

    return StructuredTool(
        name=tool.name,
        description=tool.description,
        args_schema=tool.input_schema,
        coroutine=call,
        handle_tool_error=True,  # show errors to the model instead of crashing
    )