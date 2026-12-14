from app.services.rag.hybrid_search import (
    tokenize,
    validate_search_inputs,
    calculate_bm25_scores,
    reciprocal_rank_fusion,
    hybrid_search
)


def test_tokenization():
    tokens = tokenize("Solar Panel Inspection 2026!")

    assert tokens == ["solar", "panel", "inspection", "2026"]

    print("Tokenization test passed.")


def test_empty_query_rejected():
    try:
        validate_search_inputs("", 3)
    except ValueError:
        print("Empty query validation passed.")
    else:
        raise AssertionError("Empty query was accepted.")


def test_invalid_top_k_rejected():
    for value in [0, 6, -1]:
        try:
            validate_search_inputs("solar panel", value)
        except ValueError:
            continue
        else:
            raise AssertionError(
                f"Invalid top_k was accepted: {value}"
            )

    print("Invalid top_k validation passed.")


def test_non_integer_top_k_rejected():
    try:
        validate_search_inputs("solar panel", 2.5)
    except TypeError:
        print("Non-integer top_k validation passed.")
    else:
        raise AssertionError("Non-integer top_k was accepted.")


def test_bm25_keyword_ranking():
    documents = [
        {
            "chunk_id": "chunk-1",
            "content": "Solar panel dust accumulation inspection evidence"
        },
        {
            "chunk_id": "chunk-2",
            "content": "Vegetation shading around solar installation"
        },
        {
            "chunk_id": "chunk-3",
            "content": "Solar panel surface cleaning and dust inspection"
        }
    ]

    results = calculate_bm25_scores(
        "solar panel dust inspection",
        documents
    )

    assert len(results) == 3
    assert results[0]["chunk_id"] in {"chunk-1", "chunk-3"}
    assert results[0]["bm25_score"] > 0
    assert results[0]["bm25_score"] >= results[-1]["bm25_score"]

    print("BM25 keyword ranking test passed.")
    print("Matching documents:", len(results))


def test_no_keyword_matches():
    documents = [
        {
            "chunk_id": "chunk-1",
            "content": "Solar panel inspection"
        }
    ]

    results = calculate_bm25_scores(
        "underwater volcano",
        documents
    )

    assert results == []

    print("No-keyword-match test passed.")


def test_reciprocal_rank_fusion():
    vector_results = [
        {
            "chunk_id": "chunk-1",
            "source": "solar.md",
            "content": "Solar panel dust inspection",
            "similarity_score": 0.90,
            "cosine_distance": 0.10
        },
        {
            "chunk_id": "chunk-2",
            "source": "vegetation.md",
            "content": "Vegetation shading inspection",
            "similarity_score": 0.80,
            "cosine_distance": 0.20
        }
    ]

    keyword_results = [
        {
            "chunk_id": "chunk-2",
            "source": "vegetation.md",
            "content": "Vegetation shading inspection",
            "bm25_score": 4.0
        },
        {
            "chunk_id": "chunk-3",
            "source": "manual.pdf",
            "content": "Solar panel dust accumulation",
            "bm25_score": 2.0
        }
    ]

    results = reciprocal_rank_fusion(
        vector_results,
        keyword_results
    )

    assert len(results) == 3
    assert results[0]["chunk_id"] == "chunk-2"
    assert results[0]["vector_rank"] == 2
    assert results[0]["keyword_rank"] == 1
    assert results[0]["rrf_score"] > 0

    print("Reciprocal Rank Fusion test passed.")


def test_live_hybrid_search():
    query = (
        "What evidence is required when inspecting dust "
        "accumulation on solar panels?"
    )

    results = hybrid_search(
        query=query,
        top_k=5
    )

    assert isinstance(results, list)
    assert 1 <= len(results) <= 5

    chunk_ids = [
        result["chunk_id"]
        for result in results
    ]

    assert len(chunk_ids) == len(set(chunk_ids))

    rrf_scores = [
        result["rrf_score"]
        for result in results
    ]

    assert rrf_scores == sorted(rrf_scores, reverse=True)

    for result in results:
        assert result["chunk_id"]
        assert result["source"]
        assert result["content"].strip()
        assert result["rrf_score"] > 0

    print("\nLive hybrid search passed.")
    print("Retrieved and reranked chunks:", len(results))

    for index, result in enumerate(results, start=1):
        print(f"\nResult {index}")
        print("Source:", result["source"])
        print("Section:", result["section_title"])
        print("Vector rank:", result["vector_rank"])
        print("Keyword rank:", result["keyword_rank"])
        print("BM25:", round(result["bm25_score"], 4))
        print("RRF:", round(result["rrf_score"], 6))


if __name__ == "__main__":
    test_tokenization()
    test_empty_query_rejected()
    test_invalid_top_k_rejected()
    test_non_integer_top_k_rejected()
    test_bm25_keyword_ranking()
    test_no_keyword_matches()
    test_reciprocal_rank_fusion()
    test_live_hybrid_search()

    print("\nALL HYBRID SEARCH TESTS PASSED!")
