from unittest.mock import patch

from app.services.rag.rag_pipeline import run_rag_pipeline


def test_empty_question():
    try:
        run_rag_pipeline("")
    except ValueError:
        print("Empty question validation passed.")
        return

    raise AssertionError("Empty question was accepted.")


def test_invalid_top_k():
    try:
        run_rag_pipeline("solar inspection", top_k=10)
    except ValueError:
        print("Invalid top_k validation passed.")
        return

    raise AssertionError("Invalid top_k was accepted.")


def test_non_integer_top_k():
    try:
        run_rag_pipeline("solar inspection", top_k="five")
    except TypeError:
        print("Non-integer top_k validation passed.")
        return

    raise AssertionError("Non-integer top_k was accepted.")


@patch("app.services.rag.rag_pipeline.hybrid_search")
def test_no_retrieved_chunks(mock_search):
    mock_search.return_value = []

    result = run_rag_pipeline("Unknown inspection question")

    assert result["status"] == "insufficient_context"
    assert result["insufficient_context"] is True
    assert result["retrieved_chunks"] == []
    assert result["citations"] == []

    print("No-result abstention passed.")


@patch("app.services.rag.rag_pipeline.generate_grounded_answer")
@patch("app.services.rag.rag_pipeline.hybrid_search")
def test_successful_pipeline(mock_search, mock_answer):
    mock_search.return_value = [
        {
            "chunk_id": "solar_panel_surface-0003",
            "source": "solar_panel_surface.md",
            "section_title": "Required Evidence",
            "rrf_score": 0.03
        }
    ]

    mock_answer.return_value = {
        "status": "answered",
        "answer": "Clear photographs and inspection details are required.",
        "insufficient_context": False,
        "citations": [
            {
                "chunk_id": "solar_panel_surface-0003",
                "source": "solar_panel_surface.md",
                "section_title": "Required Evidence",
                "page_number": None
            }
        ]
    }

    result = run_rag_pipeline(
        "What evidence is required?",
        top_k=5
    )

    assert result["status"] == "answered"
    assert result["insufficient_context"] is False
    assert len(result["retrieved_chunks"]) == 1
    assert len(result["citations"]) == 1

    print("Successful RAG pipeline test passed.")


if __name__ == "__main__":
    test_empty_question()
    test_invalid_top_k()
    test_non_integer_top_k()
    test_no_retrieved_chunks()
    test_successful_pipeline()

    print("\nALL RAG PIPELINE TESTS PASSED!")
