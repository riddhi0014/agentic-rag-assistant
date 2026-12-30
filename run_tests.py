"""Run the test questions and save the answers for checking.

Usage: python run_tests.py        (all questions)
       python run_tests.py 3 5    (only these questions)
"""

import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path

from langchain_google_genai import ChatGoogleGenerativeAI

from agent.graph import build_graph
from agent.mcp_client import connect
from agent.tools import load_tools
from project_mcp.config import get_gemini_api_key, get_gemini_model

QUESTIONS = Path("tests/questions.json")
RESULTS = Path("tests/results.md")
PAUSE_SECONDS = 30  # gap between questions, to stay within per-minute limits


async def ask(graph, question: str) -> tuple[list[str], str]:
    """Run one question. Return the tools called and the final answer."""
    called, answer = [], ""
    async for update in graph.astream(
        {"messages": [("user", question)]},
        {"recursion_limit": 25},
        stream_mode="updates",
    ):
        for node, output in update.items():
            if node != "agent":
                continue
            message = output["messages"][-1]
            for call in message.tool_calls:
                print(f"  -> {call['name']}", flush=True)
            called += [call["name"] for call in message.tool_calls]
            if not message.tool_calls:
                answer = message.text
    return called, answer


async def main(wanted: list[int]) -> None:
    tests = json.loads(QUESTIONS.read_text())
    if wanted:
        tests = [test for test in tests if test["id"] in wanted]
    model_name = get_gemini_model()
    # Give up on a slow or refused request and show why, instead of waiting quietly.
    model = ChatGoogleGenerativeAI(
        model=model_name, api_key=get_gemini_api_key(), timeout=180, max_retries=2
    )

    with RESULTS.open("a") as report:
        report.write(f"\n# Run {datetime.now():%Y-%m-%d %H:%M}, model {model_name}\n")

        async with connect() as session:
            graph = build_graph(model, await load_tools(session))

            for index, test in enumerate(tests):
                if index:
                    await asyncio.sleep(PAUSE_SECONDS)
                print(f"Question {test['id']}: {test['question']}")
                try:
                    called, answer = await ask(graph, test["question"])
                except Exception as error:
                    print(f"  Stopped: {type(error).__name__}: {str(error)[:200]}")
                    report.write(f"\n## Question {test['id']}: not completed\n")
                    break

                missing = [
                    name for name in test["must_call"]
                    if not any(name in tool for tool in called)
                ]
                tools_check = f"missing {missing}" if missing else "OK"
                print(f"  {len(called)} tool calls, required tools: {tools_check}")
                report.write(
                    f"\n## Question {test['id']}: {test['question']}\n\n"
                    f"**Expected:** {test['expected']}\n\n"
                    f"**Answer:**\n\n{answer}\n\n"
                    f"**Tools ({len(called)}):** {', '.join(called)}\n\n"
                    f"**Required tools:** {tools_check}\n\n"
                    "**My verdict (pass / partial / fail):**\n"
                )
                report.flush()

    print(f"\nSaved to {RESULTS}")


if __name__ == "__main__":
    asyncio.run(main([int(arg) for arg in sys.argv[1:]]))