from app.services.rag.hybrid_search import hybrid_search
from app.services.rag.answer_generator import generate_grounded_answer


def run_rag_pipeline(
    query: str,
    top_k: int = 5
) -> dict:

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Question cannot be empty.")

    if isinstance(top_k, bool) or not isinstance(top_k, int):
        raise TypeError("top_k must be an integer.")

    if not 1 <= top_k <= 5:
        raise ValueError("top_k must be between 1 and 5.")

    retrieved_chunks = hybrid_search(
        query=query,
        top_k=top_k
    )

    if not retrieved_chunks:
        return {
            "status": "insufficient_context",
            "question": query,
            "answer": "I don't know based on the available inspection documents.",
            "retrieved_chunks": [],
            "citations": [],
            "insufficient_context": True
        }

    answer_result = generate_grounded_answer(
        query=query,
        retrieved_chunks=retrieved_chunks
    )

    return {
        "status": answer_result["status"],
        "question": query,
        "answer": answer_result["answer"],
        "retrieved_chunks": [
            {
                "chunk_id": chunk["chunk_id"],
                "source": chunk["source"],
                "section_title": chunk.get("section_title"),
                "rrf_score": chunk.get("rrf_score")
            }
            for chunk in retrieved_chunks
        ],
        "citations": answer_result["citations"],
        "insufficient_context": answer_result["insufficient_context"]
    }


if __name__ == "__main__":
    question = (
        "What evidence is required when inspecting solar panel surfaces?"
    )

    result = run_rag_pipeline(question)

    print("\nFIELDPROOF COMPLETE RAG PIPELINE")
    print("================================")

    print("\nQuestion:")
    print(result["question"])

    print("\nStatus:")
    print(result["status"])

    print("\nAnswer:")
    print(result["answer"])

    print("\nRetrieved chunks:")

    for chunk in result["retrieved_chunks"]:
        print(
            chunk["chunk_id"],
            "|",
            chunk["source"],
            "|",
            chunk["section_title"]
        )

    print("\nCitations:")

    for citation in result["citations"]:
        print(citation)

    print("\nInsufficient context:", result["insufficient_context"])
