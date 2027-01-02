"""The chat commands for looking at and deleting memories. No model calls."""

from memory import store
from project_mcp.config import ConfigError, get_project_id, get_user_id

HELP = "Commands: /memories lists what is saved, /forget <number> deletes one."


async def run(text: str) -> str:
    """Carry out one command and return the reply to show."""
    command, _, argument = text.partition(" ")
    try:
        user, project = get_user_id(), get_project_id()
        if command == "/memories":
            rows = await store.list_active(user, project)
            if not rows:
                return "No memories saved yet."
            return "\n".join(
                f"{r['id']}. [{r['category']}] {r['content']} "
                f"({r['created_at'].astimezone():%d %b %Y})"
                for r in rows
            )
        if command == "/forget":
            number = argument.strip()
            if not number.isdigit():
                return "Use it like this: /forget 3"
            deleted = await store.forget(user, project, int(number))
            return "Forgotten." if deleted else f"There is no memory {number}."
        return HELP
    except (ConfigError, store.MemoryStoreError) as error:
        return str(error)