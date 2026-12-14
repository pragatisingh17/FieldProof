from app.services.rag.rag_evaluator import (
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
    citation_validity,
    evaluate_retrieval_case,
    calculate_average_metrics
)


def test_precision():
    retrieved = ["a", "b", "c", "d", "e"]
    expected = ["a", "c"]

    score = precision_at_k(retrieved, expected, 5)

    assert score == 0.4

    print("Precision@5 test passed.")


def test_recall():
    retrieved = ["a", "b", "c", "d", "e"]
    expected = ["a", "c", "f"]

    score = recall_at_k(retrieved, expected, 5)

    assert abs(score - (2 / 3)) < 0.000001

    print("Recall@5 test passed.")


def test_reciprocal_rank():
    retrieved = ["x", "y", "a", "b"]
    expected = ["a"]

    score = reciprocal_rank(retrieved, expected)

    assert abs(score - (1 / 3)) < 0.000001

    print("Mean reciprocal rank calculation passed.")


def test_missing_relevant_document():
    score = reciprocal_rank(
        ["x", "y", "z"],
        ["missing"]
    )

    assert score == 0.0

    print("Missing relevant document test passed.")


def test_valid_citations():
    retrieved = [
        {"chunk_id": "chunk-a"},
        {"chunk_id": "chunk-b"}
    ]

    citations = [
        {"chunk_id": "chunk-a"}
    ]

    assert citation_validity(citations, retrieved) is True

    print("Valid citation evaluation passed.")


def test_invalid_citations():
    retrieved = [
        {"chunk_id": "chunk-a"}
    ]

    citations = [
        {"chunk_id": "fake-chunk"}
    ]

    assert citation_validity(citations, retrieved) is False

    print("Invalid citation evaluation passed.")


def test_case_metrics():
    retrieved = [
        {"chunk_id": "chunk-a"},
        {"chunk_id": "chunk-b"},
        {"chunk_id": "chunk-c"}
    ]

    expected = ["chunk-a", "chunk-c"]

    result = evaluate_retrieval_case(
        retrieved,
        expected,
        k=3
    )

    assert result["precision_at_k"] == 2 / 3
    assert result["recall_at_k"] == 1.0
    assert result["reciprocal_rank"] == 1.0

    print("Combined retrieval metrics test passed.")


def test_average_metrics():
    results = [
        {
            "precision_at_k": 0.5,
            "recall_at_k": 1.0,
            "reciprocal_rank": 1.0
        },
        {
            "precision_at_k": 1.0,
            "recall_at_k": 0.5,
            "reciprocal_rank": 0.5
        }
    ]

    average = calculate_average_metrics(results)

    assert average["average_precision_at_k"] == 0.75
    assert average["average_recall_at_k"] == 0.75
    assert average["mean_reciprocal_rank"] == 0.75

    print("Average evaluation metrics test passed.")


if __name__ == "__main__":
    test_precision()
    test_recall()
    test_reciprocal_rank()
    test_missing_relevant_document()
    test_valid_citations()
    test_invalid_citations()
    test_case_metrics()
    test_average_metrics()

    print("\nALL RAG EVALUATION TESTS PASSED!")
