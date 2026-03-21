#!/usr/bin/env python3
"""Command-line interface for querying ChromaDB courses collections."""

import csv
import re
import sys
from pathlib import Path
from typing import List, Optional, Tuple, Dict

# Project root (parent of src/) — this file lives at src/courses/retrieval/
PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv
load_dotenv(PROJECT_ROOT / ".env")

import chromadb
from src.courses.ingestion.chromadb_setup import get_chromadb_persist_dir, query_courses
from src.courses.retrieval.personas import get_persona, list_persona_keys, persona_embedding_suffix


def _parse_persona_from_argv(argv: List[str]) -> Tuple[List[str], Optional[str]]:
    """Remove --persona <name> and return (remaining_argv, persona_key_or_none)."""
    out = []
    persona_key = None
    i = 0
    while i < len(argv):
        if argv[i] == "--persona" and i + 1 < len(argv):
            persona_key = argv[i + 1]
            i += 2
            continue
        out.append(argv[i])
        i += 1
    return out, persona_key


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


def _normalize_query_for_match(q: str) -> str:
    """Lowercase + collapse whitespace so golden rows match despite minor spacing."""
    return " ".join(q.strip().split()).lower()


def _normalize_persona_key(persona_key: Optional[str]) -> Optional[str]:
    if not persona_key or not str(persona_key).strip():
        return None
    return str(persona_key).strip().lower()


def _golden_rows_for_query(query: str, golden_path: Path) -> List[Tuple[str, Dict[str, str]]]:
    """Return [(persona_key_lower_or_empty, row), ...] for rows whose query matches."""
    nq = _normalize_query_for_match(query)
    out: List[Tuple[str, Dict[str, str]]] = []
    with open(golden_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if _normalize_query_for_match(row["query"]) != nq:
                continue
            p = (row.get("persona") or "").strip().lower()
            out.append((p, row))
    return out


def _select_golden_row(
    matches: List[Tuple[str, Dict[str, str]]], persona_key: Optional[str]
) -> Optional[Dict[str, str]]:
    """Pick the row for eval: persona-specific match, else generic (empty persona)."""
    if not matches:
        return None
    wanted = _normalize_persona_key(persona_key)
    if wanted:
        for p, row in matches:
            if p == wanted:
                return row
    for p, row in matches:
        if not p:
            return row
    return None


def get_expected_for_query(
    query: str, golden_path: Path, persona_key: Optional[str] = None
) -> set:
    """Get expected course titles from golden dataset.

    If the CSV has a ``persona`` column: when ``--persona`` is used, the row with that
    persona wins; otherwise the row with an empty ``persona`` is used (legacy rows).
    Multiple rows may share the same ``query`` with different ``persona`` values.
    """
    row = _select_golden_row(_golden_rows_for_query(query, golden_path), persona_key)
    if not row:
        return set()
    return parse_expected_titles(row["answer"])


def golden_row_matched_but_unparsed(
    query: str, golden_path: Path, persona_key: Optional[str] = None
) -> bool:
    """True if the selected row matches but parse_expected_titles produced no titles."""
    row = _select_golden_row(_golden_rows_for_query(query, golden_path), persona_key)
    if not row:
        return False
    return len(parse_expected_titles(row["answer"])) == 0


def main():
    if len(sys.argv) < 2:
        print("Usage: query_courses_cli.py \"<query>\" [collection_name] [n_results] [--eval] [--rrf] [--rerank] [--llm-filter] [--llm-intent]")
        print("  query: Search query (required)")
        print("  collection_name: courses or courses-o (default: courses)")
        print("  n_results: Number of results (default: 5)")
        print("  --eval: Compute precision/recall if query exists in golden dataset (uses persona column when --persona is set)")
        print("  --rrf: Fuse results from courses and courses-o using Reciprocal Rank Fusion")
        print("  --rerank: Re-rank with cross-encoder and filter by relevance (score >= 0.2)")
        print("  --llm-filter: Use LLM to label results as relevant/irrelevant and filter")
        print("  --llm-intent: Classify query with LLM; apply Chroma metadata filters (author, difficulty) + duration post-filter")
        print("  --no-distance-filter: Disable distance filter (default: drop results with distance > 0.8)")
        print(f"  --persona <name>: Steer search for a learner profile ({', '.join(list_persona_keys())})")
        sys.exit(1)

    argv_rest, persona_key = _parse_persona_from_argv(sys.argv[1:])
    all_flags = ("--eval", "--rrf", "--rerank", "--llm-filter", "--llm-intent", "--no-distance-filter")
    args = [a for a in argv_rest if a not in all_flags]
    do_eval = "--eval" in sys.argv
    use_rrf = "--rrf" in sys.argv
    use_rerank = "--rerank" in sys.argv
    use_llm_filter = "--llm-filter" in sys.argv
    use_llm_intent = "--llm-intent" in sys.argv
    use_distance_filter = "--no-distance-filter" not in sys.argv

    query = args[0]
    collection = args[1] if len(args) > 1 else "courses"
    n_results = int(args[2]) if len(args) > 2 else 5

    client = chromadb.PersistentClient(path=str(get_chromadb_persist_dir()))
    max_distance = 0.8 if use_distance_filter else None
    intent_report: dict = {}
    persona_obj = get_persona(persona_key)
    persona_suffix = persona_embedding_suffix(persona_key) if persona_obj else None
    if persona_key and not persona_obj:
        print(
            f"Warning: unknown --persona {persona_key!r}; use one of: {', '.join(list_persona_keys())}. "
            "Searching without persona bias.\n"
        )

    if use_rrf:
        results = query_courses(
            client, query, n_results=n_results,
            collections=["courses", "courses-o"],
            rerank=use_rerank,
            llm_filter=use_llm_filter,
            max_distance=max_distance,
            llm_intent=use_llm_intent,
            intent_report=intent_report,
            persona_query_suffix=persona_suffix,
        )
        collection = "courses+courses-o (RRF)"
    else:
        results = query_courses(
            client, query, n_results=n_results, collection_name=collection,
            rerank=use_rerank,
            llm_filter=use_llm_filter,
            max_distance=max_distance,
            llm_intent=use_llm_intent,
            intent_report=intent_report,
            persona_query_suffix=persona_suffix,
        )

    retrieved_titles = [m.get("title", m.get("key", "")) for m in results["metadatas"][0]]
    rerank_scores = results.get("rerank_scores", [[]])[0]

    filter_suffix = []
    if use_rerank:
        filter_suffix.append("cross-encoder rerank")
    if use_llm_filter:
        filter_suffix.append("LLM filter")
    if use_llm_intent:
        filter_suffix.append("LLM intent + metadata where")
    if persona_obj:
        filter_suffix.append(f"persona={persona_obj.label}")
    suffix = " + " + ", ".join(filter_suffix) if filter_suffix else ""
    print(f'Query: "{query}"')
    if persona_obj:
        print(f"Persona: {persona_obj.label} — {persona_obj.summary}")
        if intent_report.get("persona_query_suffix"):
            print(f"  (embedding bias: {intent_report['persona_query_suffix'][:120]}{'...' if len(intent_report['persona_query_suffix']) > 120 else ''})")
    if intent_report:
        print("LLM intent classification:")
        print(f"  intent_types: {intent_report.get('intent_types')}")
        print(f"  semantic_query (embedding): {intent_report.get('semantic_query')!r}")
        print(f"  where: {intent_report.get('where')}")
        if intent_report.get("max_duration_weeks") is not None or intent_report.get("min_duration_weeks") is not None:
            print(f"  duration_weeks: min={intent_report.get('min_duration_weeks')} max={intent_report.get('max_duration_weeks')}")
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
        golden_path = PROJECT_ROOT / "tests" / "data" / "courses_golden_dataset.csv"
        if golden_path.exists():
            expected = get_expected_for_query(query, golden_path, persona_key)
            if expected:
                precision, recall = compute_precision_recall(retrieved_titles, expected)
                f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
                print()
                print("Evaluation (vs golden dataset):")
                print(f"  Precision: {precision:.4f}")
                print(f"  Recall:    {recall:.4f}")
                print(f"  F1:        {f1:.4f}")
            else:
                print()
                if golden_row_matched_but_unparsed(query, golden_path, persona_key):
                    print(
                        "(Eval skipped: golden row matched this query but answer text did not parse "
                        "into titles. Use lines like: 1. Course Title by Author | Duration: ...)"
                    )
                else:
                    print(
                        "(Eval skipped: no golden row for this query string. "
                        "Multi-word queries must be quoted for the shell, e.g. "
                        f'\"Beginner course by Lisa Park\". Your first arg was: {query!r})'
                    )
        else:
            print(f"\n(Golden dataset not found at {golden_path})")


if __name__ == "__main__":
    main()
