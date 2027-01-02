"""Test memory search with the real embedding model, and show the scores.

Uses a separate test user. It costs 7 embedding requests.
"""

import asyncio

from memory import store
from memory.embeddings import EmbeddingError
from project_mcp.config import ConfigError

USER, PROJECT = "test-user", "test-project"

MEMORIES = [
    ("semantic", "profile", "Works on the frontend of the food delivery app"),
    ("semantic", "preference", "Prefers short answers"),
    ("semantic", "profile", "Is responsible for the payment screens"),
    ("episodic", "event", "Investigated why Google sign-in was not finished"),
]

QUERIES = [
    "What is my job on this team?",
    "What did we look into about logging in?",
    "What is the weather like on Mars?",  # nothing here should match
]


async def clean() -> None:
    for row in await store.list_active(USER, PROJECT):
        await store.forget(USER, PROJECT, row["id"])


async def main() -> None:
    await clean()
    for type, category, content in MEMORIES:
        await store.add(USER, PROJECT, type, category, content)

    for query in QUERIES:
        print(f"\nSearch: {query}")
        # No cut-off here, so that we can see every score and choose a good one.
        for row in await store.search(USER, PROJECT, query, min_similarity=-1):
            kept = "kept   " if row["similarity"] >= store.MIN_SIMILARITY else "dropped"
            print(
                f"  {kept}  similarity {row['similarity']:.2f}  score {row['score']:.2f}"
                f"  {row['content']}"
            )
    await clean()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (ConfigError, EmbeddingError, store.MemoryStoreError) as error:
        raise SystemExit(str(error))