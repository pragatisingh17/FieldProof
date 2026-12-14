from sqlalchemy import select

from app.db.database import SessionLocal
from app.models.knowledge_chunk import KnowledgeChunk
from app.services.rag.embedding_service import generate_query_embedding


MIN_TOP_K = 1
MAX_TOP_K = 5


def validate_retrieval_inputs(query: str, top_k: int) -> None:
    if not isinstance(query, str) or not query.strip():
        raise ValueError("Search query must be a non-empty string.")

    if isinstance(top_k, bool) or not isinstance(top_k, int):
        raise TypeError("top_k must be an integer.")

    if not MIN_TOP_K <= top_k <= MAX_TOP_K:
        raise ValueError(
            f"top_k must be between {MIN_TOP_K} and {MAX_TOP_K}."
        )


def retrieve_relevant_chunks(
    query: str,
    top_k: int = 5,
    document_type: str | None = None
) -> list[dict]:

    validate_retrieval_inputs(query, top_k)

    query_embedding = generate_query_embedding(query.strip())

    distance_expression = (
        KnowledgeChunk.embedding.cosine_distance(query_embedding)
    )

    statement = (
        select(
            KnowledgeChunk,
            distance_expression.label("distance")
        )
    )

    if document_type is not None:
        if not isinstance(document_type, str) or not document_type.strip():
            raise ValueError("document_type must be a non-empty string.")

        statement = statement.where(
            KnowledgeChunk.document_type == document_type.strip()
        )

    statement = (
        statement
        .order_by(distance_expression.asc())
        .limit(top_k)
    )

    session = SessionLocal()

    try:
        rows = session.execute(statement).all()

        results = []

        for chunk, distance in rows:
            distance = float(distance)

            results.append({
                "chunk_id": chunk.chunk_id,
                "source": chunk.source,
                "source_path": chunk.source_path,
                "document_type": chunk.document_type,
                "page_number": chunk.page_number,
                "section_title": chunk.section_title,
                "extraction_method": chunk.extraction_method,
                "chunk_index": chunk.chunk_index,
                "content": chunk.content,
                "cosine_distance": distance,
                "similarity_score": 1.0 - distance
            })

        return results

    finally:
        session.close()


def print_retrieval_results(results: list[dict]) -> None:
    print("\nFIELDPROOF SEMANTIC RETRIEVAL")
    print("============================\n")

    if not results:
        print("No relevant knowledge chunks were found.")
        return

    print("Retrieved chunks:", len(results))

    for index, result in enumerate(results, start=1):
        print(f"\n--- RESULT {index} ---")
        print("Chunk ID:", result["chunk_id"])
        print("Source:", result["source"])
        print("Document type:", result["document_type"])
        print("Page:", result["page_number"])
        print("Section:", result["section_title"])
        print(
            "Similarity score:",
            round(result["similarity_score"], 4)
        )
        print("Content:")
        print(result["content"])

    print("\nRetrieval completed successfully.")


if __name__ == "__main__":
    question = (
        "What evidence is required when inspecting dust "
        "accumulation on solar panels?"
    )

    retrieved_chunks = retrieve_relevant_chunks(
        query=question,
        top_k=5
    )

    print_retrieval_results(retrieved_chunks)
