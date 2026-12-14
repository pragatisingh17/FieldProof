import json
from pathlib import Path

from app.services.rag.vector_store import (
    get_knowledge_chunk_count,
    get_existing_chunk_ids,
    prepare_chunk_record,
    upsert_knowledge_chunks
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
EMBEDDINGS_FILE = PROJECT_ROOT / "data" / "embeddings.json"


def load_test_chunks():
    with EMBEDDINGS_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    return data["chunks"]


def test_vector_dimension_validation():
    invalid_chunk = {
        "chunk_id": "test-invalid",
        "source": "test.md",
        "document_type": "inspection_procedure",
        "content": "Test content",
        "embedding": [0.1, 0.2, 0.3]
    }

    try:
        prepare_chunk_record(invalid_chunk)
    except ValueError:
        print("Invalid vector dimension rejection passed.")
    else:
        raise AssertionError(
            "Invalid vector dimensions were accepted."
        )


def test_empty_content_rejected():
    invalid_chunk = {
        "chunk_id": "test-empty",
        "source": "test.md",
        "document_type": "inspection_procedure",
        "content": "",
        "embedding": [0.1] * 768
    }

    try:
        prepare_chunk_record(invalid_chunk)
    except ValueError:
        print("Empty content rejection passed.")
    else:
        raise AssertionError("Empty content was accepted.")


def test_vector_storage():
    chunks = load_test_chunks()

    before_count = get_knowledge_chunk_count()

    first_write = upsert_knowledge_chunks(chunks)

    expected_ids = {chunk["chunk_id"] for chunk in chunks}
    stored_ids = get_existing_chunk_ids(list(expected_ids))

    first_count = get_knowledge_chunk_count()

    assert stored_ids == expected_ids, "Not all chunks were stored."

    print("Initial vector storage passed.")
    print("Rows affected:", first_write)
    print("Database chunks:", first_count)

    second_write = upsert_knowledge_chunks(chunks)

    second_count = get_knowledge_chunk_count()

    assert second_count == first_count, (
        "Duplicate records were created during the second write."
    )

    second_stored_ids = get_existing_chunk_ids(list(expected_ids))

    assert second_stored_ids == expected_ids

    print("Duplicate-safe upsert test passed.")
    print("Second write affected rows:", second_write)
    print("Database count before:", before_count)
    print("Database count after:", second_count)


if __name__ == "__main__":
    test_vector_dimension_validation()
    test_empty_content_rejected()
    test_vector_storage()

    print("\nALL VECTOR STORAGE TESTS PASSED!")
