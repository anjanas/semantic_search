#!/usr/bin/env python3
"""
Evaluate ChromaDB course retrieval using the golden dataset.
Computes precision and recall for each query and reports averages.
"""

import csv
import re
import sys
from pathlib import Path
from typing import Optional, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv
load_dotenv(PROJECT_ROOT / ".env")

import chromadb
from src.courses.ingestion.chromadb_setup import get_chromadb_persist_dir, query_courses
from src.courses.retrieval.personas import persona_embedding_suffix


def parse_expected_titles(answer: str) -> set[str]:
    """Parse course titles from golden dataset answer format.
    Format: '1. Title by Author | Duration: ...'
    """
    titles = set()
    # Match "N. Title by Author" - title is between number+dot and " by "
    for line in answer.strip().split("\n"):
        line = line.strip()
        match = re.match(r"^\d+\.\s+(.+?)\s+by\s+", line)
        if match:
            titles.add(match.group(1).strip())
    return titles


def compute_precision_recall(retrieved: list, relevant: set) -> Tuple[float, float]:
    """Compute precision and recall for a single query.
    Precision = |relevant ∩ retrieved| / |retrieved|
    Recall = |relevant ∩ retrieved| / |relevant|
    """
    retrieved_set = set(retrieved)
    tp = len(retrieved_set & relevant)

    precision = tp / len(retrieved) if retrieved else 0.0
    recall = tp / len(relevant) if relevant else 0.0

    return precision, recall


def evaluate(
    collection_name: str = "courses",
    n_results: int = 10,
    golden_dataset_path: Optional[Path] = None,
    use_rrf: bool = False,
    use_rerank: bool = False,
    use_llm_filter: bool = False,
) -> dict:
    """Evaluate retrieval against golden dataset."""
    golden_path = golden_dataset_path or PROJECT_ROOT / "tests" / "data" / "courses_golden_dataset.csv"
    if not golden_path.exists():
        raise FileNotFoundError(f"Golden dataset not found: {golden_path}")

    client = chromadb.PersistentClient(path=str(get_chromadb_persist_dir()))

    # Load golden dataset (optional ``persona`` column steers embedding query per row)
    queries = []
    with open(golden_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            persona = (row.get("persona") or "").strip()
            queries.append({
                "query": row["query"],
                "persona": persona,
                "expected_titles": parse_expected_titles(row["answer"]),
            })

    precisions = []
    recalls = []

    for item in queries:
        query = item["query"]
        expected = item["expected_titles"]
        persona_suffix = (
            persona_embedding_suffix(item["persona"]) if item.get("persona") else None
        )

        if use_rrf:
            results = query_courses(
                client, query, n_results=n_results,
                collections=["courses", "courses-o"],
                rerank=use_rerank,
                llm_filter=use_llm_filter,
                max_distance=None,
                persona_query_suffix=persona_suffix or None,
            )
        else:
            results = query_courses(
                client, query, n_results=n_results,
                collection_name=collection_name,
                rerank=use_rerank,
                llm_filter=use_llm_filter,
                max_distance=None,
                persona_query_suffix=persona_suffix or None,
            )
        retrieved_titles = [m["title"] for m in results["metadatas"][0]]

        precision, recall = compute_precision_recall(retrieved_titles, expected)
        precisions.append(precision)
        recalls.append(recall)

    macro_precision = sum(precisions) / len(precisions) if precisions else 0.0
    macro_recall = sum(recalls) / len(recalls) if recalls else 0.0

    # F1 = 2 * P * R / (P + R)
    macro_f1 = (
        2 * macro_precision * macro_recall / (macro_precision + macro_recall)
        if (macro_precision + macro_recall) > 0
        else 0.0
    )

    return {
        "macro_precision": macro_precision,
        "macro_recall": macro_recall,
        "macro_f1": macro_f1,
        "n_queries": len(queries),
        "per_query": list(zip(precisions, recalls)),
    }


def main():
    collection = sys.argv[1] if len(sys.argv) > 1 else "courses"
    n_results = int(sys.argv[2]) if len(sys.argv) > 2 else 10

    print(f"Evaluating collection: {collection} (n_results={n_results})")
    print("-" * 50)

    metrics = evaluate(collection_name=collection, n_results=n_results)

    print(f"Queries evaluated: {metrics['n_queries']}")
    print(f"Macro Precision:  {metrics['macro_precision']:.4f}")
    print(f"Macro Recall:    {metrics['macro_recall']:.4f}")
    print(f"Macro F1:        {metrics['macro_f1']:.4f}")


if __name__ == "__main__":
    main()
