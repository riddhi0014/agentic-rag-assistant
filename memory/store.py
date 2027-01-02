"""Saves, searches and deletes long-term memories. Knows nothing about the agent."""

from contextlib import asynccontextmanager

import psycopg
from psycopg.rows import dict_row

from memory import embeddings
from project_mcp.config import get_memory_db_password

# Ranking: mostly meaning, plus a little for importance and recency.
SIMILARITY_WEIGHT = 0.80
IMPORTANCE_WEIGHT = 0.15
RECENCY_WEIGHT = 0.05
MIN_SIMILARITY = 0.57  # weaker matches are dropped; set from real test scores
MAX_RESULTS = 5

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
    vector = str(await embeddings.embed_memory(content.strip()))
    async with _database() as db:
        row = await (await db.execute(
            """INSERT INTO memories (user_id, project, type, category, content,
                                     entity, importance, source_chat, embedding)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s::vector)
               ON CONFLICT DO NOTHING
               RETURNING id""",
            (user_id, project, type, category, content.strip(), entity,
             importance, source_chat, vector),
        )).fetchone()
    return row["id"] if row else None


async def supersede(user_id: str, project: str, old_id: int, content: str) -> int | None:
    """Replace an active memory with a newer one, keeping the old one as history."""
    vector = str(await embeddings.embed_memory(content.strip()))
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
                                     entity, importance, source_chat, embedding)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s::vector)
               ON CONFLICT DO NOTHING
               RETURNING id""",
            (user_id, project, old["type"], old["category"], content.strip(),
             old["entity"], old["importance"], old["source_chat"], vector),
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


async def search(
    user_id: str,
    project: str,
    query: str,
    type: str | None = None,
    entity: str | None = None,
    min_similarity: float = MIN_SIMILARITY,
) -> list[dict]:
    """Hybrid search: filter by metadata, compare meaning, rank, keep the best."""
    vector = str(await embeddings.embed_query(query))
    async with _database() as db:
        return await (await db.execute(
            """WITH candidates AS (          -- 1. metadata filter
                   SELECT id, type, category, entity, content, importance,
                          created_at,
                          1 - (embedding <=> %(vector)s::vector) AS similarity
                   FROM memories             -- 2. similarity of meaning
                   WHERE user_id = %(user)s AND project = %(project)s
                     AND status = 'active' AND embedding IS NOT NULL
                     AND category <> 'preference'  -- always given to the agent anyway
                     AND (%(type)s::text IS NULL OR type = %(type)s)
                     AND (%(entity)s::text IS NULL OR lower(entity) = lower(%(entity)s))
               )
               SELECT *,                     -- 3. ranking
                      %(w_sim)s * similarity
                      + %(w_imp)s * (importance / 3.0)
                      + %(w_rec)s * CASE
                          WHEN type = 'semantic' THEN 1.0   -- facts do not age
                          ELSE 1.0 / (1 + extract(epoch FROM now() - created_at)
                                          / (30 * 86400))
                        END AS score
               FROM candidates
               WHERE similarity >= %(minimum)s
               ORDER BY score DESC
               LIMIT %(limit)s               -- 4. selection""",
            {
                "vector": vector, "user": user_id, "project": project,
                "type": type, "entity": entity, "minimum": min_similarity,
                "limit": MAX_RESULTS, "w_sim": SIMILARITY_WEIGHT,
                "w_imp": IMPORTANCE_WEIGHT, "w_rec": RECENCY_WEIGHT,
            },
        )).fetchall()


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