"""Saves, lists and deletes long-term memories. Knows nothing about the agent."""

from contextlib import asynccontextmanager

import psycopg
from psycopg.rows import dict_row

from project_mcp.config import get_memory_db_password

# The embedding column stays empty until search is added.
SCHEMA = """
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS memories (
    id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id       TEXT NOT NULL,
    project       TEXT NOT NULL,
    type          TEXT NOT NULL CHECK (type IN ('semantic', 'episodic')),
    category      TEXT NOT NULL
                  CHECK (category IN ('preference', 'profile', 'decision', 'event')),
    entity        TEXT,
    content       TEXT NOT NULL,
    importance    SMALLINT NOT NULL DEFAULT 2 CHECK (importance BETWEEN 1 AND 3),
    status        TEXT NOT NULL DEFAULT 'active'
                  CHECK (status IN ('active', 'superseded')),
    superseded_by BIGINT REFERENCES memories (id),
    embedding     vector(768),
    source_chat   TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- The same active memory cannot be stored twice.
CREATE UNIQUE INDEX IF NOT EXISTS memories_no_duplicates
    ON memories (user_id, project, lower(content)) WHERE status = 'active';
"""


class MemoryStoreError(Exception):
    """The memory database could not be used."""


@asynccontextmanager
async def _database():
    """Connect, make sure the table exists, and save changes on success."""
    try:
        connection = await psycopg.AsyncConnection.connect(
            host="127.0.0.1",
            port=5433,
            dbname="memory",
            user="assistant",
            password=get_memory_db_password(),
            connect_timeout=5,
            row_factory=dict_row,
        )
        async with connection:  # commits, or undoes everything on an error
            await connection.execute(SCHEMA)
            yield connection
    except psycopg.Error as error:
        raise MemoryStoreError(
            f"Memory database problem: {str(error).strip()[:300]}\n"
            "Is Docker Desktop open? Try: docker compose up -d"
        ) from error


async def add(
    user_id: str,
    project: str,
    type: str,
    category: str,
    content: str,
    entity: str | None = None,
    importance: int = 2,
    source_chat: str | None = None,
) -> int | None:
    """Save one memory. Return its ID, or None if it is already saved."""
    async with _database() as db:
        row = await (await db.execute(
            """INSERT INTO memories (user_id, project, type, category, content,
                                     entity, importance, source_chat)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
               ON CONFLICT DO NOTHING
               RETURNING id""",
            (user_id, project, type, category, content.strip(), entity,
             importance, source_chat),
        )).fetchone()
    return row["id"] if row else None


async def supersede(user_id: str, project: str, old_id: int, content: str) -> int | None:
    """Replace an active memory with a newer one, keeping the old one as history."""
    async with _database() as db:
        old = await (await db.execute(
            """UPDATE memories SET status = 'superseded', updated_at = now()
               WHERE id = %s AND user_id = %s AND project = %s AND status = 'active'
               RETURNING type, category, entity, importance, source_chat""",
            (old_id, user_id, project),
        )).fetchone()
        if not old:
            return None
        new = await (await db.execute(
            """INSERT INTO memories (user_id, project, type, category, content,
                                     entity, importance, source_chat)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
               ON CONFLICT DO NOTHING
               RETURNING id""",
            (user_id, project, old["type"], old["category"], content.strip(),
             old["entity"], old["importance"], old["source_chat"]),
        )).fetchone()
        if not new:  # the new text already exists: link to that one instead
            new = await (await db.execute(
                """SELECT id FROM memories WHERE user_id = %s AND project = %s
                   AND lower(content) = lower(%s) AND status = 'active'""",
                (user_id, project, content.strip()),
            )).fetchone()
        if new:
            await db.execute(
                "UPDATE memories SET superseded_by = %s WHERE id = %s",
                (new["id"], old_id),
            )
    return new["id"] if new else None


async def list_active(user_id: str, project: str) -> list[dict]:
    """Return the memories currently in use, oldest first."""
    async with _database() as db:
        return await (await db.execute(
            """SELECT id, type, category, content, created_at FROM memories
               WHERE user_id = %s AND project = %s AND status = 'active'
               ORDER BY id""",
            (user_id, project),
        )).fetchall()


async def forget(user_id: str, project: str, memory_id: int) -> int:
    """Delete a memory and every older version of it. Return how many rows went."""
    async with _database() as db:
        result = await db.execute(
            """WITH RECURSIVE versions AS (
                   SELECT id FROM memories
                   WHERE id = %s AND user_id = %s AND project = %s
                   UNION
                   SELECT m.id FROM memories m
                   JOIN versions v ON m.superseded_by = v.id
               )
               DELETE FROM memories WHERE id IN (SELECT id FROM versions)""",
            (memory_id, user_id, project),
        )
        return result.rowcount