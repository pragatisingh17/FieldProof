import math
import re
from collections import Counter

from sqlalchemy import select

from app.db.database import SessionLocal
from app.models.knowledge_chunk import KnowledgeChunk
from app.services.rag.retrieval_service import retrieve_relevant_chunks


BM25_K1 = 1.5
BM25_B = 0.75
RRF_CONSTANT = 60

MIN_TOP_K = 1
MAX_TOP_K = 5


def tokenize(text: str) -> list[str]:
    if not isinstance(text, str):
        raise TypeError("Text to tokenize must be a string.")

    return re.findall(r"[a-z0-9]+", text.lower())


def validate_search_inputs(query: str, top_k: int) -> None:
    if not isinstance(query, str) or not query.strip():
        raise ValueError("Search query must be a non-empty string.")

    if isinstance(top_k, bool) or not isinstance(top_k, int):
        raise TypeError("top_k must be an integer.")

    if not MIN_TOP_K <= top_k <= MAX_TOP_K:
        raise ValueError(
            f"top_k must be between {MIN_TOP_K} and {MAX_TOP_K}."
        )


def calculate_bm25_scores(
    query: str,
    documents: list[dict]
) -> list[dict]:

    query_tokens = set(tokenize(query))

    if not query_tokens or not documents:
        return []

    tokenized_documents = [
        tokenize(document.get("content", ""))
        for document in documents
    ]

    document_count = len(documents)

    document_lengths = [
        len(tokens)
        for tokens in tokenized_documents
    ]

    average_length = (
        sum(document_lengths) / document_count
        if document_count else 0
    )

    document_frequencies = Counter()

    for tokens in tokenized_documents:
        document_frequencies.update(set(tokens))

    scored_documents = []

    for index, document in enumerate(documents):
        term_frequencies = Counter(tokenized_documents[index])
        document_length = document_lengths[index]

        score = 0.0

        for term in query_tokens:
            frequency = term_frequencies.get(term, 0)

            if frequency == 0:
                continue

            document_frequency = document_frequencies[term]

            inverse_document_frequency = math.log(
                1 + (
                    document_count - document_frequency + 0.5
                ) / (
                    document_frequency + 0.5
                )
            )

            length_normalization = (
                BM25_K1 * (
                    1 - BM25_B
                    + BM25_B * document_length / average_length
                )
                if average_length > 0
                else BM25_K1
            )

            term_score = (
                inverse_document_frequency
                * frequency
                * (BM25_K1 + 1)
                / (frequency + length_normalization)
            )

            score += term_score

        if score > 0:
            scored_documents.append({
                **document,
                "bm25_score": float(score)
            })

    return sorted(
        scored_documents,
        key=lambda item: item["bm25_score"],
        reverse=True
    )


def get_all_knowledge_chunks() -> list[dict]:
    session = SessionLocal()

    try:
        chunks = session.execute(
            select(KnowledgeChunk)
        ).scalars().all()

        return [
            {
                "chunk_id": chunk.chunk_id,
                "source": chunk.source,
                "source_path": chunk.source_path,
                "document_type": chunk.document_type,
                "page_number": chunk.page_number,
                "section_title": chunk.section_title,
                "extraction_method": chunk.extraction_method,
                "chunk_index": chunk.chunk_index,
                "content": chunk.content
            }
            for chunk in chunks
        ]

    finally:
        session.close()


def reciprocal_rank_fusion(
    vector_results: list[dict],
    keyword_results: list[dict],
    rrf_constant: int = RRF_CONSTANT
) -> list[dict]:

    if (
        isinstance(rrf_constant, bool)
        or not isinstance(rrf_constant, int)
        or rrf_constant < 1
    ):
        raise ValueError("rrf_constant must be a positive integer.")

    combined = {}

    for rank, result in enumerate(vector_results, start=1):
        chunk_id = result["chunk_id"]

        if chunk_id not in combined:
            combined[chunk_id] = dict(result)
            combined[chunk_id]["vector_rank"] = None
            combined[chunk_id]["keyword_rank"] = None
            combined[chunk_id]["bm25_score"] = 0.0
            combined[chunk_id]["rrf_score"] = 0.0

        combined[chunk_id]["vector_rank"] = rank
        combined[chunk_id]["rrf_score"] += (
            1.0 / (rrf_constant + rank)
        )

    for rank, result in enumerate(keyword_results, start=1):
        chunk_id = result["chunk_id"]

        if chunk_id not in combined:
            combined[chunk_id] = dict(result)
            combined[chunk_id]["vector_rank"] = None
            combined[chunk_id]["keyword_rank"] = None
            combined[chunk_id]["similarity_score"] = None
            combined[chunk_id]["cosine_distance"] = None
            combined[chunk_id]["rrf_score"] = 0.0

        combined[chunk_id]["keyword_rank"] = rank
        combined[chunk_id]["bm25_score"] = result["bm25_score"]
        combined[chunk_id]["rrf_score"] += (
            1.0 / (rrf_constant + rank)
        )

    return sorted(
        combined.values(),
        key=lambda item: (
            item["rrf_score"],
            item["bm25_score"],
            item.get("similarity_score") or 0.0
        ),
        reverse=True
    )


def hybrid_search(
    query: str,
    top_k: int = 5
) -> list[dict]:

    validate_search_inputs(query, top_k)

    all_chunks = get_all_knowledge_chunks()

    if not all_chunks:
        return []

    vector_results = retrieve_relevant_chunks(
        query=query,
        top_k=top_k
    )

    keyword_results = calculate_bm25_scores(
        query=query,
        documents=all_chunks
    )

    keyword_results = keyword_results[:top_k * 2]

    reranked_results = reciprocal_rank_fusion(
        vector_results=vector_results,
        keyword_results=keyword_results
    )

    return reranked_results[:top_k]


def print_hybrid_results(results: list[dict]) -> None:
    print("\nFIELDPROOF HYBRID SEARCH")
    print("=======================\n")

    if not results:
        print("No matching knowledge chunks were found.")
        return

    print("Final results:", len(results))

    for index, result in enumerate(results, start=1):
        print(f"\n--- RERANKED RESULT {index} ---")
        print("Chunk ID:", result["chunk_id"])
        print("Source:", result["source"])
        print("Section:", result["section_title"])
        print("Vector rank:", result["vector_rank"])
        print("Keyword rank:", result["keyword_rank"])
        print("BM25 score:", round(result["bm25_score"], 4))
        print("RRF score:", round(result["rrf_score"], 6))
        print("Content:")
        print(result["content"])

    print("\nHybrid search and reranking completed.")


if __name__ == "__main__":
    question = (
        "What evidence is required when inspecting dust "
        "accumulation on solar panels?"
    )

    results = hybrid_search(
        query=question,
        top_k=5
    )

    print_hybrid_results(results)
