import json
from pathlib import Path

from app.services.rag.hybrid_search import hybrid_search
from app.services.rag.rag_evaluator import (
    evaluate_retrieval_case,
    calculate_average_metrics
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]

EVALUATION_FILE = (
    PROJECT_ROOT / "data" / "rag_evaluation.json"
)


def run_evaluation():

    with open(
        EVALUATION_FILE,
        "r",
        encoding="utf-8-sig"
    ) as file:
        dataset = json.load(file)

    cases = dataset.get("evaluation_cases", [])

    if not cases:
        raise ValueError("No evaluation cases were found.")

    all_results = []

    print("\nFIELDPROOF RAG RETRIEVAL EVALUATION")
    print("==================================")

    for case in cases:

        question = case["question"]
        expected_ids = case["expected_chunk_ids"]

        retrieved = hybrid_search(
            query=question,
            top_k=5
        )

        metrics = evaluate_retrieval_case(
            retrieved_chunks=retrieved,
            expected_ids=expected_ids,
            k=5
        )

        all_results.append(metrics)

        print("\n----------------------------------")
        print("Case:", case["case_id"])
        print("Question:", question)

        print("\nExpected relevant chunks:")
        for chunk_id in expected_ids:
            print("-", chunk_id)

        print("\nRetrieved chunks:")
        for rank, chunk in enumerate(retrieved, start=1):
            print(
                rank,
                chunk["chunk_id"],
                "|",
                chunk["source"],
                "|",
                chunk.get("section_title")
            )

        print("\nMetrics:")
        print("Precision@5:", round(metrics["precision_at_k"], 4))
        print("Recall@5:", round(metrics["recall_at_k"], 4))
        print("Reciprocal Rank:", round(metrics["reciprocal_rank"], 4))

    averages = calculate_average_metrics(all_results)

    print("\n==================================")
    print("OVERALL EVALUATION RESULTS")
    print("==================================")

    print(
        "Average Precision@5:",
        round(averages["average_precision_at_k"], 4)
    )

    print(
        "Average Recall@5:",
        round(averages["average_recall_at_k"], 4)
    )

    print(
        "Mean Reciprocal Rank:",
        round(averages["mean_reciprocal_rank"], 4)
    )

    output_file = PROJECT_ROOT / "data" / "rag_evaluation_results.json"

    with open(
        output_file,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            {
                "case_results": all_results,
                "overall_metrics": averages
            },
            file,
            indent=4
        )

    print("\nEvaluation results saved to:")
    print(output_file)


if __name__ == "__main__":
    run_evaluation()
