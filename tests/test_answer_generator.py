import json
from unittest.mock import MagicMock, patch

from app.services.rag.answer_generator import (
    generate_grounded_answer,
    prepare_context
)


SAMPLE_CHUNKS = [
    {
        "chunk_id": "solar_panel_surface-0003",
        "source": "solar_panel_surface.md",
        "section_title": "Required Evidence",
        "page_number": None,
        "content": (
            "Clear photographs of the panel surface. "
            "Equipment ID. Technician name. Inspection date."
        )
    }
]


def test_empty_question():
    try:
        generate_grounded_answer("", SAMPLE_CHUNKS)
    except ValueError:
        print("Empty question validation passed.")
        return

    raise AssertionError("Empty question was accepted.")


def test_empty_context():
    result = generate_grounded_answer(
        "What evidence is required?",
        []
    )

    assert result["status"] == "insufficient_context"
    assert result["insufficient_context"] is True
    assert result["citations"] == []

    print("Empty context abstention passed.")


def test_context_preparation():
    context = prepare_context(SAMPLE_CHUNKS)

    assert len(context) == 1
    assert context[0]["chunk_id"] == "solar_panel_surface-0003"

    print("Context preparation passed.")


@patch("app.services.rag.answer_generator.get_gemini_client")
def test_valid_answer_and_citation(mock_get_client):
    mock_client = MagicMock()

    mock_response = MagicMock()
    mock_response.text = json.dumps({
        "answer": "Clear panel photographs and inspection details are required.",
        "insufficient_context": False,
        "citations": ["solar_panel_surface-0003"]
    })

    mock_client.models.generate_content.return_value = mock_response
    mock_get_client.return_value = mock_client

    result = generate_grounded_answer(
        "What evidence is required?",
        SAMPLE_CHUNKS
    )

    assert result["status"] == "answered"
    assert result["insufficient_context"] is False
    assert len(result["citations"]) == 1
    assert (
        result["citations"][0]["chunk_id"]
        == "solar_panel_surface-0003"
    )

    print("Valid answer and citation test passed.")


@patch("app.services.rag.answer_generator.get_gemini_client")
def test_fabricated_citation_is_rejected(mock_get_client):
    mock_client = MagicMock()

    mock_response = MagicMock()
    mock_response.text = json.dumps({
        "answer": "The inspection requires a photograph.",
        "insufficient_context": False,
        "citations": ["fabricated-chunk-999"]
    })

    mock_client.models.generate_content.return_value = mock_response
    mock_get_client.return_value = mock_client

    result = generate_grounded_answer(
        "What evidence is required?",
        SAMPLE_CHUNKS
    )

    assert result["status"] == "insufficient_context"
    assert result["citations"] == []

    print("Fabricated citation rejection passed.")


@patch("app.services.rag.answer_generator.get_gemini_client")
def test_model_abstention(mock_get_client):
    mock_client = MagicMock()

    mock_response = MagicMock()
    mock_response.text = json.dumps({
        "answer": "I don't know.",
        "insufficient_context": True,
        "citations": []
    })

    mock_client.models.generate_content.return_value = mock_response
    mock_get_client.return_value = mock_client

    result = generate_grounded_answer(
        "What is the actual electrical output?",
        SAMPLE_CHUNKS
    )

    assert result["status"] == "insufficient_context"
    assert result["citations"] == []

    print("Model abstention test passed.")


if __name__ == "__main__":
    test_empty_question()
    test_empty_context()
    test_context_preparation()
    test_valid_answer_and_citation()
    test_fabricated_citation_is_rejected()
    test_model_abstention()

    print("\nALL ANSWER GENERATOR TESTS PASSED!")
