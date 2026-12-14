
import json
from pathlib import Path

from app.services.rag.embedding_service import (
    MODEL_NAME,
    EMBEDDING_DIMENSIONS,
    generate_document_embeddings
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]

INPUT_FILE = PROJECT_ROOT / "data" / "chunks.json"

OUTPUT_FILE = PROJECT_ROOT / "data" / "embeddings.json"

BATCH_SIZE = 20


def load_chunks() -> list[dict]:
    if not INPUT_FILE.is_file():
        raise FileNotFoundError(
            f"Chunk file not found: {INPUT_FILE}"
        )

    with INPUT_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    chunks = data.get("chunks", [])

    if not chunks:
        raise ValueError("No chunks found in chunks.json.")

    for index, chunk in enumerate(chunks):
        if not chunk.get("chunk_id"):
            raise ValueError(f"Chunk {index} has no chunk_id.")

        if not chunk.get("content", "").strip():
            raise ValueError(
                f"Chunk {chunk.get('chunk_id')} has empty content."
            )

    return chunks


def build_embeddings() -> dict:
    print("\nFIELDPROOF EMBEDDING PIPELINE")
    print("=============================\n")

    chunks = load_chunks()

    print("Chunks loaded:", len(chunks))
    print("Model:", MODEL_NAME)
    print("Dimensions:", EMBEDDING_DIMENSIONS)
    print("Batch size:", BATCH_SIZE)

    embedded_chunks = []

    total_batches = (
        len(chunks) + BATCH_SIZE - 1
    ) // BATCH_SIZE

    for batch_start in range(0, len(chunks), BATCH_SIZE):
        batch_end = min(
            batch_start + BATCH_SIZE,
            len(chunks)
        )

        batch = chunks[batch_start:batch_end]

        print(
            f"\nProcessing batch "
            f"{(batch_start // BATCH_SIZE) + 1}/{total_batches}",
            flush=True
        )

        texts = [
            chunk["content"]
            for chunk in batch
        ]

        vectors = generate_document_embeddings(texts)

        for chunk, vector in zip(batch, vectors):
            embedded_chunks.append({
                **chunk,
                "embedding": vector
            })

        print(
            f"Embedded {len(batch)} chunks successfully.",
            flush=True
        )

    if len(embedded_chunks) != len(chunks):
        raise RuntimeError(
            "Some chunks did not receive embeddings."
        )

    result = {
        "project": "FieldProof",
        "model": MODEL_NAME,
        "dimensions": EMBEDDING_DIMENSIONS,
        "task_type": "RETRIEVAL_DOCUMENT",
        "total_embeddings": len(embedded_chunks),
        "chunks": embedded_chunks
    }

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(
            result,
            file,
            indent=2,
            ensure_ascii=False
        )

    print("\nEMBEDDING GENERATION COMPLETED")
    print("==============================")
    print("Total chunks:", len(chunks))
    print("Total embeddings:", len(embedded_chunks))
    print("Dimensions:", EMBEDDING_DIMENSIONS)
    print("Output file:", OUTPUT_FILE)

    return result


if __name__ == "__main__":
    build_embeddings()
