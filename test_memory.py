"""Test the memory table: add, refuse a duplicate, update, list and delete.

Uses a separate test user, so your real memories are not touched.
"""

import asyncio

from memory import store
from memory.embeddings import EmbeddingError
from project_mcp.config import ConfigError

USER, PROJECT = "test-user", "test-project"


async def show(title: str) -> None:
    print(f"\n{title}")
    for row in await store.list_active(USER, PROJECT):
        print(f"  {row['id']}. [{row['category']}] {row['content']}")


async def main() -> None:
    # Clear anything left over from an earlier run.
    for row in await store.list_active(USER, PROJECT):
        await store.forget(USER, PROJECT, row["id"])

    first = await store.add(
        USER, PROJECT, "semantic", "profile", "Works on the frontend"
    )
    again = await store.add(
        USER, PROJECT, "semantic", "profile", "works on the frontend"
    )
    print("Duplicate refused:", again is None)
    await show("After adding:")

    second = await store.supersede(USER, PROJECT, first, "Works on the backend")
    await show("After updating (only the new one should show):")

    removed = await store.forget(USER, PROJECT, second)
    print(f"\nForgot it: {removed} rows deleted (the new and the old version)")
    await show("After forgetting (should be empty):")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (ConfigError, EmbeddingError, store.MemoryStoreError) as error:
        raise SystemExit(str(error))