#!/usr/bin/env python3
"""Command-line interface for querying ChromaDB courses collections."""

import csv
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root))

from dotenv import load_dotenv
load_dotenv(root / ".env")

import chromadb
from src.chromadb_setup import query_courses


def parse_expected_titles(answer: str) -> set:
    """Parse course titles from golden dataset answer format."""
    titles = set()
    for line in answer.strip().split("\n"):
        line = line.strip()
        match = re.match(r"^\d+\.\s+(.+?)\s+by\s+", line)
        if match:
            titles.add(match.group(1).strip())
    return titles


def compute_precision_recall(retrieved: list, relevant: set) -> tuple:
    """Compute precision and recall. Returns (precision, recall)."""
    retrieved_set = set(retrieved)
    tp = len(retrieved_set & relevant)
    precision = tp / len(retrieved) if retrieved else 0.0
    recall = tp / len(relevant) if relevant else 0.0
    return precision, recall


BOOST_FLAGS = ("--boost-ecommerce", "--boost-jira", "--boost-slack", "--boost-architecture")

def expand_query_for_boost(query: str, boost: str) -> str:
    """Expand query with source-specific terms to boost that source in retrieval."""
    boost_terms = {
        "ecommerce": "ecommerce incident report payment failure root cause analysis",
        "jira": "jira ticket issue bug story task",
        "slack": "slack message channel discussion",
        "architecture": "architecture documentation system design components",
    }
    terms = boost_terms.get(boost, "")
    return f"{query} {terms}".strip() if terms else query


def get_expected_for_query(query: str, golden_path: Path) -> set:
    """Get expected course titles for a query from golden dataset."""
    with open(golden_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row["query"].strip().lower() == query.strip().lower():
                return parse_expected_titles(row["answer"])
    return set()


def main():
    if len(sys.argv) < 2:
        print("Usage: query_courses_cli.py \"<query>\" [collection_name] [n_results] [--eval] [--rrf] [--rerank] [--llm-filter]")
        print("  query: Search query (required)")
        print("  collection_name: courses, courses-o, root-cause, or architecture (default: courses)")
        print("  n_results: Number of results (default: 5)")
        print("  --eval: Compute precision/recall if query exists in golden dataset")
        print("  --rrf: Fuse results from courses and courses-o using Reciprocal Rank Fusion")
        print("  --rerank: Re-rank with cross-encoder and filter by relevance (score >= 0.2)")
        print("  --llm-filter: Use LLM to label results as relevant/irrelevant and filter")
        print("  --no-distance-filter: Disable distance filter (default: drop results with distance > 0.7)")
        print("  --boost-ecommerce: Expand query to boost ecommerce incident docs (root-cause only)")
        print("  --boost-jira: Expand query to boost Jira docs (root-cause only)")
        print("  --boost-slack: Expand query to boost Slack docs (root-cause only)")
        print("  --boost-architecture: Expand query to boost architecture docs (root-cause only)")
        sys.exit(1)

    all_flags = ("--eval", "--rrf", "--rerank", "--llm-filter", "--no-distance-filter",
                 "--boost-ecommerce", "--boost-jira", "--boost-slack", "--boost-architecture")
    args = [a for a in sys.argv[1:] if a not in all_flags]
    do_eval = "--eval" in sys.argv
    use_rrf = "--rrf" in sys.argv
    use_rerank = "--rerank" in sys.argv
    use_llm_filter = "--llm-filter" in sys.argv
    use_distance_filter = "--no-distance-filter" not in sys.argv
    boost = None
    if "--boost-ecommerce" in sys.argv:
        boost = "ecommerce"
    elif "--boost-jira" in sys.argv:
        boost = "jira"
    elif "--boost-slack" in sys.argv:
        boost = "slack"
    elif "--boost-architecture" in sys.argv:
        boost = "architecture"

    query = args[0]
    collection = args[1] if len(args) > 1 else "courses"
    n_results = int(args[2]) if len(args) > 2 else 5

    # Query expansion for root-cause collection
    if collection == "root-cause" and boost:
        query = expand_query_for_boost(query, boost)

    client = chromadb.PersistentClient(path=str(root / "data" / "chromadb"))
    # root-cause and architecture use different embedding scale; skip distance filter
    skip_distance = collection in ("root-cause", "architecture")
    max_distance = 0.7 if (use_distance_filter and not skip_distance) else None
    if use_rrf:
        results = query_courses(
            client, query, n_results=n_results,
            collections=["courses", "courses-o"],
            rerank=use_rerank,
            llm_filter=use_llm_filter,
            max_distance=max_distance,
        )
        collection = "courses+courses-o (RRF)"
    else:
        results = query_courses(
            client, query, n_results=n_results, collection_name=collection,
            rerank=use_rerank,
            llm_filter=use_llm_filter,
            max_distance=max_distance,
        )

    retrieved_titles = [m.get("title", m.get("key", "")) for m in results["metadatas"][0]]
    rerank_scores = results.get("rerank_scores", [[]])[0]

    filter_suffix = []
    if use_rerank:
        filter_suffix.append("cross-encoder rerank")
    if use_llm_filter:
        filter_suffix.append("LLM filter")
    if boost:
        filter_suffix.append(f"boost-{boost}")
    suffix = " + " + ", ".join(filter_suffix) if filter_suffix else ""
    print(f'Query: "{query}"')
    print(f'Collection: {collection}{suffix}')
    print(f'Top {len(results["metadatas"][0])} results:')
    for i, (doc, meta, dist) in enumerate(
        zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ),
        1,
    ):
        score_str = f" | relevance: {rerank_scores[i-1]:.4f}" if i <= len(rerank_scores) else ""
        if "title" in meta:
            print(f"  {i}. {meta['title']} by {meta['author']} | Duration: {meta['duration']} | Difficulty: {meta['difficulty']} (distance: {dist:.3f}{score_str})")
        else:
            src = meta.get("source", "?")
            key = meta.get("key", "")
            preview = (doc[:80] + "...") if len(doc) > 80 else doc
            print(f"  {i}. [{src}] {key} (distance: {dist:.3f}{score_str})")
            print(f"      {preview}")

    # Compute precision and recall if --eval and query in golden dataset
    if do_eval:
        golden_path = root / "tests" / "data" / "courses_golden_dataset.csv"
        if golden_path.exists():
            expected = get_expected_for_query(query, golden_path)
            if expected:
                precision, recall = compute_precision_recall(retrieved_titles, expected)
                f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
                print()
                print("Evaluation (vs golden dataset):")
                print(f"  Precision: {precision:.4f}")
                print(f"  Recall:    {recall:.4f}")
                print(f"  F1:        {f1:.4f}")
            else:
                print("\n(Query not found in golden dataset - no precision/recall)")
        else:
            print(f"\n(Golden dataset not found at {golden_path})")


if __name__ == "__main__":
    main()
