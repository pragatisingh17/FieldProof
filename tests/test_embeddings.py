
import json
import math
from pathlib import Path

from app.services.rag.embedding_service import (
    EMBEDDING_DIMENSIONS,
    validate_embedding,
    generate_document_embeddings,
    generate_query_embedding
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]

EMBEDDINGS_FILE = PROJECT_ROOT / "data" / "embeddings.json"


def test_embedding_validation():
    valid_vector = [0.1] * EMBEDDING_DIMENSIONS

    result = validate_embedding(valid_vector)

    assert len(result) == EMBEDDING_DIMENSIONS
    assert all(math.isfinite(value) for value in result)

    print("Embedding dimension validation passed.")


def test_invalid_embedding_rejected():
    try:
        validate_embedding([0.1, 0.2, 0.3])
    except ValueError:
        print("Invalid embedding rejection passed.")
    else:
        raise AssertionError(
            "Invalid embedding dimensions were not rejected."
        )


def test_empty_document_batch():
    result = generate_document_embeddings([])

    assert result == []

    print("Empty batch validation passed.")


def test_empty_query_rejected():
    try:
        generate_query_embedding("   ")
    except ValueError:
        print("Empty query validation passed.")
    else:
        raise AssertionError(
            "An empty query was not rejected."
        )


def test_saved_embeddings():
    if not EMBEDDINGS_FILE.is_file():
        raise FileNotFoundError(
            f"Run the embedding pipeline first: {EMBEDDINGS_FILE}"
        )

    with EMBEDDINGS_FILE.open(
        "r",
        encoding="utf-8"
    ) as file:
        data = json.load(file)

    chunks = data.get("chunks", [])

    assert chunks
    assert data["model"] == "gemini-embedding-001"
    assert data["dimensions"] == EMBEDDING_DIMENSIONS
    assert data["task_type"] == "RETRIEVAL_DOCUMENT"
    assert data["total_embeddings"] == len(chunks)

    chunk_ids = [
        chunk["chunk_id"]
        for chunk in chunks
    ]

    assert len(chunk_ids) == len(set(chunk_ids))

    for chunk in chunks:
        vector = chunk["embedding"]

        assert len(vector) == EMBEDDING_DIMENSIONS
        assert all(
            isinstance(value, (int, float))
            and math.isfinite(value)
            for value in vector
        )

        assert chunk["content"].strip()
        assert chunk["source"]

    print("Saved embedding integrity test passed.")
    print("Validated vectors:", len(chunks))
    print("Dimensions per vector:", EMBEDDING_DIMENSIONS)


if __name__ == "__main__":
    test_embedding_validation()
    test_invalid_embedding_rejected()
    test_empty_document_batch()
    test_empty_query_rejected()
    test_saved_embeddings()

    print("\nALL EMBEDDING TESTS PASSED!")
