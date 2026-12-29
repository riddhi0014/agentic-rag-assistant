"""Ask the agent a question.

Usage: python ask.py "What did we decide about login tokens?"
"""

import asyncio
import sys

from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.errors import GraphRecursionError

from agent.graph import build_graph
from agent.mcp_client import connect
from agent.tools import load_tools
from project_mcp.config import ConfigError, get_gemini_api_key, get_gemini_model

# Each model turn and each tool turn counts as one step.
MAX_STEPS = 25


async def main(question: str) -> None:
    model = ChatGoogleGenerativeAI(
        model=get_gemini_model(), api_key=get_gemini_api_key()
    )

    async with connect() as session:
        graph = build_graph(model, await load_tools(session))
        inputs = {"messages": [("user", question)]}

        # Print each step as it happens, so we can see what the agent does.
        try:
            async for update in graph.astream(
                inputs, {"recursion_limit": MAX_STEPS}, stream_mode="updates"
            ):
                for node, output in update.items():
                    message = output["messages"][-1]
                    if node == "agent" and message.tool_calls:
                        for call in message.tool_calls:
                            print(f"-> calling {call['name']} {call['args']}")
                    elif node == "agent":
                        print(f"\n{message.text}")
        except GraphRecursionError:
            print("\nI stopped: too many steps without reaching an answer.")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit('Usage: python ask.py "your question"')
    try:
        asyncio.run(main(" ".join(sys.argv[1:])))
    except ConfigError as error:
        sys.exit(str(error))