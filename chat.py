"""Chat with the agent. Conversations are saved and can be continued later.

Usage: python chat.py          (continue the chat named "main")
       python chat.py payments (open a separate chat named "payments")
"""

import asyncio
import sys
from datetime import datetime

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from agent.graph import build_graph
from agent.mcp_client import connect
from agent.tools import load_tools
from memory import commands
from project_mcp.config import ConfigError, get_gemini_api_key, get_gemini_model

MAX_STEPS = 25
DATABASE = "chats.db"  # holds your conversations; never commit it


async def saved_messages(graph, config: dict) -> list:
    """Return everything saved so far in this chat."""
    state = await graph.aget_state(config)
    return state.values.get("messages", [])


async def repair(graph, config: dict) -> None:
    """Close off tool calls left unfinished if the program was stopped midway.

    The model rejects a history where a tool was asked for but never answered.
    """
    messages = await saved_messages(graph, config)
    if messages and isinstance(messages[-1], AIMessage) and messages[-1].tool_calls:
        missing = [
            ToolMessage(
                "Stopped before this finished.",
                tool_call_id=call["id"],
                name=call["name"],
            )
            for call in messages[-1].tool_calls
        ]
        await graph.aupdate_state(config, {"messages": missing}, as_node="tools")


async def answer(graph, question: str, config: dict) -> None:
    """Run one question, printing the tools used and the reply."""
    asked_at = datetime.now().astimezone().strftime("%d %b %Y, %H:%M")
    message = HumanMessage(question, additional_kwargs={"asked_at": asked_at})
    checked = False  # did any tool return data for this question?
    async for update in graph.astream(
        {"messages": [message]}, config, stream_mode="updates"
    ):
        for node, output in update.items():
            if node == "tools":
                checked = checked or any(
                    result.status != "error" for result in output["messages"]
                )
            message = output["messages"][-1]
            if node == "agent" and message.tool_calls:
                for call in message.tool_calls:
                    print(f"  -> {call['name']} {call['args']}", flush=True)
            elif node == "agent":
                print(f"\n{message.text}")
                if not checked:
                    print("\n(No live sources checked for this answer.)")


async def main(chat: str) -> None:
    model = ChatGoogleGenerativeAI(
        model=get_gemini_model(),
        api_key=get_gemini_api_key(),
        timeout=180,
        max_retries=2,
    )
    # One thread ID is one conversation. Later, each user's chat gets its own.
    config = {"configurable": {"thread_id": chat}, "recursion_limit": MAX_STEPS}

    async with connect() as session, AsyncSqliteSaver.from_conn_string(DATABASE) as saver:
        graph = build_graph(model, await load_tools(session), saver)
        earlier = sum(
            isinstance(m, HumanMessage) for m in await saved_messages(graph, config)
        )
        print(f'Chat "{chat}": {earlier} earlier question(s).')
        print('Ask a question. Type "exit" to stop.')
        while True:
            question = input("\nYou: ").strip()
            if question.lower() in ("exit", "quit"):
                break
            if not question:
                continue
            if question.startswith("/"):  # handled here, never sent to the model
                print(f"\n{await commands.run(question)}")
                continue
            try:
                await repair(graph, config)
                await answer(graph, question, config)
            except Exception as error:
                print(f"\nThat failed: {type(error).__name__}: {str(error)[:200]}")


if __name__ == "__main__":
    try:
        asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "main"))
    except ConfigError as error:
        raise SystemExit(str(error))
    except (KeyboardInterrupt, EOFError):
        print()