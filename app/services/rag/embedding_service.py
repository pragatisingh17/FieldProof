
import math
import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types


PROJECT_ROOT = Path(__file__).resolve().parents[3]

load_dotenv(PROJECT_ROOT / ".env")

MODEL_NAME = "gemini-embedding-001"
EMBEDDING_DIMENSIONS = 768

_client = None


def get_gemini_client():
    global _client

    if _client is not None:
        return _client

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise EnvironmentError(
            "GEMINI_API_KEY was not found. Check C:\\FIELD PROOF\\.env"
        )

    _client = genai.Client(api_key=api_key)

    return _client


def validate_embedding(
    embedding: list[float],
    expected_dimensions: int = EMBEDDING_DIMENSIONS
) -> list[float]:

    if not isinstance(embedding, list):
        raise TypeError("Embedding must be a list.")

    if len(embedding) != expected_dimensions:
        raise ValueError(
            f"Expected {expected_dimensions} dimensions, "
            f"received {len(embedding)}."
        )

    values = [float(value) for value in embedding]

    if not all(math.isfinite(value) for value in values):
        raise ValueError("Embedding contains invalid numeric values.")

    return values


def generate_document_embeddings(
    texts: list[str],
    title: str = "FieldProof Solar Inspection Knowledge Base"
) -> list[list[float]]:

    if not texts:
        return []

    if any(not isinstance(text, str) or not text.strip() for text in texts):
        raise ValueError("All embedding texts must be non-empty strings.")

    client = get_gemini_client()

    response = client.models.embed_content(
        model=MODEL_NAME,
        contents=texts,
        config=types.EmbedContentConfig(
            task_type="RETRIEVAL_DOCUMENT",
            output_dimensionality=EMBEDDING_DIMENSIONS,
            title=title
        )
    )

    if not response.embeddings:
        raise RuntimeError("Gemini returned no embeddings.")

    if len(response.embeddings) != len(texts):
        raise RuntimeError(
            "The number of returned embeddings does not match "
            "the number of input texts."
        )

    embeddings = []

    for item in response.embeddings:
        if item.values is None:
            raise RuntimeError("Gemini returned an empty embedding.")

        embeddings.append(
            validate_embedding(list(item.values))
        )

    return embeddings


def generate_query_embedding(query: str) -> list[float]:

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

    client = get_gemini_client()

    response = client.models.embed_content(
        model=MODEL_NAME,
        contents=query.strip(),
        config=types.EmbedContentConfig(
            task_type="RETRIEVAL_QUERY",
            output_dimensionality=EMBEDDING_DIMENSIONS
        )
    )

    if not response.embeddings:
        raise RuntimeError("Gemini returned no query embedding.")

    values = response.embeddings[0].values

    if values is None:
        raise RuntimeError("Gemini returned an empty query embedding.")

    return validate_embedding(list(values))
