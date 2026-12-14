from app.services.rag.retrieval_service import (
    retrieve_relevant_chunks,
    validate_retrieval_inputs
)


def test_empty_query_rejected():
    try:
        validate_retrieval_inputs("", 3)
    except ValueError:
        print("Empty query validation passed.")
    else:
        raise AssertionError("Empty query was accepted.")


def test_invalid_top_k_rejected():
    invalid_values = [0, 6, -1, 10]

    for value in invalid_values:
        try:
            validate_retrieval_inputs("solar inspection", value)
        except ValueError:
            continue
        else:
            raise AssertionError(
                f"Invalid top_k value was accepted: {value}"
            )

    print("Invalid top_k validation passed.")


def test_non_integer_top_k_rejected():
    try:
        validate_retrieval_inputs("solar inspection", 3.5)
    except TypeError:
        print("Non-integer top_k validation passed.")
    else:
        raise AssertionError("Non-integer top_k was accepted.")


def test_live_semantic_retrieval():
    query = (
        "What evidence is required when inspecting dust "
        "accumulation on solar panels?"
    )

    results = retrieve_relevant_chunks(
        query=query,
        top_k=5
    )

    assert isinstance(results, list)
    assert 1 <= len(results) <= 5, (
        "Expected between 1 and 5 retrieved chunks. "
        "Check that embeddings have been stored."
    )

    for result in results:
        assert result["chunk_id"]
        assert result["source"]
        assert result["content"].strip()
        assert isinstance(result["similarity_score"], float)
        assert isinstance(result["cosine_distance"], float)

    distances = [
        result["cosine_distance"]
        for result in results
    ]

    assert distances == sorted(distances), (
        "Results are not ordered by increasing cosine distance."
    )

    print("\nLive semantic retrieval passed.")
    print("Retrieved chunks:", len(results))

    for index, result in enumerate(results, start=1):
        print(f"\nResult {index}")
        print("Source:", result["source"])
        print("Section:", result["section_title"])
        print("Similarity:", round(result["similarity_score"], 4))


if __name__ == "__main__":
    test_empty_query_rejected()
    test_invalid_top_k_rejected()
    test_non_integer_top_k_rejected()
    test_live_semantic_retrieval()

    print("\nALL RETRIEVAL TESTS PASSED!")
