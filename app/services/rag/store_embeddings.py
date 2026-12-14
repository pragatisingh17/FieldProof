import json
from pathlib import Path

from app.services.rag.vector_store import (
    get_knowledge_chunk_count,
    get_existing_chunk_ids,
    upsert_knowledge_chunks
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]
INPUT_FILE = PROJECT_ROOT / "data" / "embeddings.json"


def load_embeddings() -> dict:
    if not INPUT_FILE.is_file():
        raise FileNotFoundError(
            f"Embedding file not found: {INPUT_FILE}"
        )

    with INPUT_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if data.get("model") != "gemini-embedding-001":
        raise ValueError("Unexpected embedding model.")

    if data.get("dimensions") != 768:
        raise ValueError("Expected 768-dimensional embeddings.")

    chunks = data.get("chunks", [])

    if not chunks:
        raise ValueError("No embedded chunks were found.")

    if data.get("total_embeddings") != len(chunks):
        raise ValueError("Embedding count does not match chunk count.")

    return data


def store_embeddings():
    print("\nFIELDPROOF VECTOR STORAGE PIPELINE")
    print("==================================\n")

    data = load_embeddings()
    chunks = data["chunks"]

    print("Embedding model:", data["model"])
    print("Vector dimensions:", data["dimensions"])
    print("Chunks to store:", len(chunks))

    before_count = get_knowledge_chunk_count()
    print("Existing database chunks:", before_count)

    affected_rows = upsert_knowledge_chunks(chunks)

    expected_ids = {chunk["chunk_id"] for chunk in chunks}
    stored_ids = get_existing_chunk_ids(list(expected_ids))

    after_count = get_knowledge_chunk_count()

    print("\nVECTOR STORAGE RESULTS")
    print("======================")
    print("Input chunks:", len(chunks))
    print("Rows inserted or updated:", affected_rows)
    print("Database chunks before:", before_count)
    print("Database chunks after:", after_count)
    print("Expected chunk IDs:", len(expected_ids))
    print("Verified stored chunk IDs:", len(stored_ids))

    if stored_ids != expected_ids:
        raise RuntimeError(
            "Some embedding records could not be verified."
        )

    print("\nAll embedded chunks have been stored successfully.")


if __name__ == "__main__":
    store_embeddings()
