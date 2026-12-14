def precision_at_k(
    retrieved_ids: list[str],
    expected_ids: list[str],
    k: int = 5
) -> float:

    if k < 1:
        raise ValueError("k must be at least 1.")

    if not expected_ids:
        return 0.0

    selected = retrieved_ids[:k]

    if not selected:
        return 0.0

    relevant_count = sum(
        1 for chunk_id in selected
        if chunk_id in expected_ids
    )

    return relevant_count / len(selected)


def recall_at_k(
    retrieved_ids: list[str],
    expected_ids: list[str],
    k: int = 5
) -> float:

    if k < 1:
        raise ValueError("k must be at least 1.")

    if not expected_ids:
        return 0.0

    selected = retrieved_ids[:k]

    relevant_count = sum(
        1 for chunk_id in expected_ids
        if chunk_id in selected
    )

    return relevant_count / len(expected_ids)


def reciprocal_rank(
    retrieved_ids: list[str],
    expected_ids: list[str]
) -> float:

    if not expected_ids:
        return 0.0

    for rank, chunk_id in enumerate(retrieved_ids, start=1):
        if chunk_id in expected_ids:
            return 1.0 / rank

    return 0.0


def citation_validity(
    citations: list[dict],
    retrieved_chunks: list[dict]
) -> bool:

    retrieved_ids = {
        chunk.get("chunk_id")
        for chunk in retrieved_chunks
    }

    if not citations:
        return False

    for citation in citations:
        chunk_id = citation.get("chunk_id")

        if not chunk_id or chunk_id not in retrieved_ids:
            return False

    return True


def evaluate_retrieval_case(
    retrieved_chunks: list[dict],
    expected_ids: list[str],
    k: int = 5
) -> dict:

    retrieved_ids = [
        chunk["chunk_id"]
        for chunk in retrieved_chunks
    ]

    return {
        "precision_at_k": precision_at_k(
            retrieved_ids,
            expected_ids,
            k
        ),
        "recall_at_k": recall_at_k(
            retrieved_ids,
            expected_ids,
            k
        ),
        "reciprocal_rank": reciprocal_rank(
            retrieved_ids,
            expected_ids
        )
    }


def calculate_average_metrics(results: list[dict]) -> dict:

    if not results:
        return {
            "average_precision_at_k": 0.0,
            "average_recall_at_k": 0.0,
            "mean_reciprocal_rank": 0.0
        }

    count = len(results)

    return {
        "average_precision_at_k": sum(
            item["precision_at_k"] for item in results
        ) / count,

        "average_recall_at_k": sum(
            item["recall_at_k"] for item in results
        ) / count,

        "mean_reciprocal_rank": sum(
            item["reciprocal_rank"] for item in results
        ) / count
    }
