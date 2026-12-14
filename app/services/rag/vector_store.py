from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from app.db.database import SessionLocal
from app.models.knowledge_chunk import KnowledgeChunk


VECTOR_DIMENSIONS = 768


def prepare_chunk_record(chunk: dict) -> dict:
    required_fields = [
        "chunk_id",
        "source",
        "document_type",
        "content",
        "embedding"
    ]

    for field in required_fields:
        if field not in chunk:
            raise ValueError(f"Chunk is missing required field: {field}")

    if not str(chunk["chunk_id"]).strip():
        raise ValueError("Chunk ID cannot be empty.")

    if not str(chunk["source"]).strip():
        raise ValueError("Chunk source cannot be empty.")

    if not str(chunk["content"]).strip():
        raise ValueError("Chunk content cannot be empty.")

    embedding = chunk["embedding"]

    if not isinstance(embedding, list):
        raise TypeError("Chunk embedding must be a list.")

    if len(embedding) != VECTOR_DIMENSIONS:
        raise ValueError(
            f"Expected {VECTOR_DIMENSIONS} dimensions, "
            f"received {len(embedding)}."
        )

    return {
        "chunk_id": str(chunk["chunk_id"]),
        "source": str(chunk["source"]),
        "source_path": chunk.get("source_path"),
        "document_type": str(chunk["document_type"]),
        "page_number": chunk.get("page_number"),
        "section_title": chunk.get("section_title"),
        "extraction_method": chunk.get("extraction_method"),
        "chunk_index": chunk.get("chunk_index"),
        "content": str(chunk["content"]),
        "embedding": [float(value) for value in embedding]
    }


def upsert_knowledge_chunks(chunks: list[dict]) -> int:
    if not chunks:
        return 0

    records = [prepare_chunk_record(chunk) for chunk in chunks]

    chunk_ids = [record["chunk_id"] for record in records]

    if len(chunk_ids) != len(set(chunk_ids)):
        raise ValueError("Duplicate chunk IDs found in input batch.")

    session = SessionLocal()

    try:
        statement = insert(KnowledgeChunk).values(records)

        update_fields = {
            "source": statement.excluded.source,
            "source_path": statement.excluded.source_path,
            "document_type": statement.excluded.document_type,
            "page_number": statement.excluded.page_number,
            "section_title": statement.excluded.section_title,
            "extraction_method": statement.excluded.extraction_method,
            "chunk_index": statement.excluded.chunk_index,
            "content": statement.excluded.content,
            "embedding": statement.excluded.embedding
        }

        statement = statement.on_conflict_do_update(
            index_elements=[KnowledgeChunk.chunk_id],
            set_=update_fields
        )

        result = session.execute(statement)
        session.commit()

        return result.rowcount or 0

    except Exception:
        session.rollback()
        raise

    finally:
        session.close()


def get_knowledge_chunk_count() -> int:
    session = SessionLocal()

    try:
        result = session.execute(
            select(func.count()).select_from(KnowledgeChunk)
        )
        return int(result.scalar_one())
    finally:
        session.close()


def get_existing_chunk_ids(chunk_ids: list[str]) -> set[str]:
    if not chunk_ids:
        return set()

    session = SessionLocal()

    try:
        result = session.execute(
            select(KnowledgeChunk.chunk_id).where(
                KnowledgeChunk.chunk_id.in_(chunk_ids)
            )
        )
        return set(result.scalars().all())
    finally:
        session.close()
