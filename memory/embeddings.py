"""Turns text into numbers that capture its meaning. Used for memory search."""

from google import genai
from google.genai import types

from project_mcp.config import get_gemini_api_key

MODEL = "gemini-embedding-2"
SIZE = 768  # must match the vector(768) column in the memory table


class EmbeddingError(Exception):
    """The embedding model could not be reached or refused the request."""


async def embed_memory(text: str) -> list[float]:
    """Embed a memory that is about to be saved."""
    return await _embed(f"title: none | text: {text}")


async def embed_query(text: str) -> list[float]:
    """Embed a search. This model expects searches to be labelled differently."""
    return await _embed(f"task: search result | query: {text}")


async def _embed(text: str) -> list[float]:
    try:
        async with genai.Client(api_key=get_gemini_api_key()).aio as client:
            result = await client.models.embed_content(
                model=MODEL,
                contents=text,
                config=types.EmbedContentConfig(output_dimensionality=SIZE),
            )
    except Exception as error:
        raise EmbeddingError(f"Could not embed text: {str(error)[:200]}") from error
    return result.embeddings[0].values