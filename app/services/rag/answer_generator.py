import json
import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types


PROJECT_ROOT = Path(__file__).resolve().parents[3]

load_dotenv(PROJECT_ROOT / ".env")

MODEL_NAME = "gemini-3.5-flash-lite"

_client = None


def get_gemini_client():
    global _client

    if _client is not None:
        return _client

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise EnvironmentError(
            "GEMINI_API_KEY was not found in C:\\FIELD PROOF\\.env"
        )

    _client = genai.Client(api_key=api_key)

    return _client


def unknown_answer(reason="The available inspection documents do not contain enough information."):
    return {
        "status": "insufficient_context",
        "answer": "I don't know based on the available inspection documents.",
        "insufficient_context": True,
        "citations": [],
        "reason": reason
    }


def prepare_context(retrieved_chunks):
    context_parts = []

    for chunk in retrieved_chunks:
        chunk_id = chunk.get("chunk_id")

        if not chunk_id:
            continue

        context_parts.append({
            "chunk_id": chunk_id,
            "source": chunk.get("source"),
            "section_title": chunk.get("section_title"),
            "page_number": chunk.get("page_number"),
            "content": chunk.get("content", "")
        })

    return context_parts


def generate_grounded_answer(
    query: str,
    retrieved_chunks: list[dict]
) -> dict:

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Question cannot be empty.")

    if not isinstance(retrieved_chunks, list):
        raise TypeError("Retrieved chunks must be a list.")

    context = prepare_context(retrieved_chunks)

    if not context:
        return unknown_answer("No usable retrieval results were found.")

    context_text = json.dumps(
        context,
        ensure_ascii=False,
        indent=2
    )

    prompt = f"""
You are FieldProof, an AI assistant for solar inspection evidence.

Answer the user's question using ONLY the supplied inspection context.

STRICT RULES:
1. Never invent facts.
2. Never use outside knowledge.
3. If the context does not answer the question, abstain.
4. If the context only partially answers the question, explain the limitation.
5. Cite every factual answer using the exact chunk_id values supplied.
6. Never create or modify a chunk_id.
7. Do not claim that physical equipment condition is verified merely because a document describes an inspection procedure.
8. An inspection manager makes the final inspection decision.
9. If evidence is insufficient, set insufficient_context to true.

Return ONLY valid JSON in this exact structure:

{{
  "answer": "Your answer here",
  "insufficient_context": false,
  "citations": ["exact-chunk-id"]
}}

If the answer is unknown, use:

{{
  "answer": "I don't know based on the available inspection documents.",
  "insufficient_context": true,
  "citations": []
}}

USER QUESTION:
{query}

AVAILABLE INSPECTION CONTEXT:
{context_text}
"""

    client = get_gemini_client()

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.1,
            response_mime_type="application/json"
        )
    )

    response_text = response.text

    if not response_text:
        return unknown_answer("The language model returned an empty response.")

    try:
        result = json.loads(response_text)
    except (json.JSONDecodeError, TypeError):
        return unknown_answer("The language model returned invalid JSON.")

    if not isinstance(result, dict):
        return unknown_answer("The language model returned an invalid response.")

    answer = result.get("answer")
    insufficient = result.get("insufficient_context")
    requested_citations = result.get("citations")

    if not isinstance(answer, str) or not answer.strip():
        return unknown_answer("The generated answer was empty.")

    if not isinstance(insufficient, bool):
        return unknown_answer("The insufficient-context field was invalid.")

    if not isinstance(requested_citations, list):
        return unknown_answer("The citation list was invalid.")

    valid_chunks = {
        chunk["chunk_id"]: chunk
        for chunk in context
    }

    valid_citations = []

    for citation_id in requested_citations:
        if (
            isinstance(citation_id, str)
            and citation_id in valid_chunks
            and citation_id not in valid_citations
        ):
            valid_citations.append(citation_id)

    if insufficient:
        return unknown_answer(
            "The model determined that the available context was insufficient."
        )

    if not valid_citations:
        return unknown_answer(
            "The generated answer did not contain a valid source citation."
        )

    citation_details = []

    for citation_id in valid_citations:
        chunk = valid_chunks[citation_id]

        citation_details.append({
            "chunk_id": citation_id,
            "source": chunk.get("source"),
            "section_title": chunk.get("section_title"),
            "page_number": chunk.get("page_number")
        })

    return {
        "status": "answered",
        "answer": answer.strip(),
        "insufficient_context": False,
        "citations": citation_details,
        "reason": None
    }


if __name__ == "__main__":
    from app.services.rag.hybrid_search import hybrid_search

    question = (
        "What evidence is required when inspecting solar panel surfaces?"
    )

    chunks = hybrid_search(question, top_k=5)

    result = generate_grounded_answer(
        query=question,
        retrieved_chunks=chunks
    )

    print("\nFIELDPROOF RAG ANSWER")
    print("=====================")
    print("\nStatus:", result["status"])
    print("\nAnswer:", result["answer"])
    print("\nCitations:")

    for citation in result["citations"]:
        print(citation)
