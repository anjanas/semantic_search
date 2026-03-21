#!/usr/bin/env python3
"""
LLM-based course query classification: map user text to metadata filters + semantic query.

Outputs ChromaDB-compatible `where` clauses on author / difficulty, and optional
duration bounds applied as a post-filter (duration is stored as strings like "8 weeks").
"""

from __future__ import annotations

import json
import logging
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from src.phoenix_llm_instrumentation import ensure_openai_traced_for_phoenix

logger = logging.getLogger(__name__)

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None


@dataclass
class CourseQueryIntent:
    """Structured intent for course search."""

    semantic_query: str
    intent_types: List[str] = field(default_factory=list)
    author: Optional[str] = None
    difficulty: Optional[str] = None  # Beginner | Intermediate | Advanced
    max_duration_weeks: Optional[int] = None
    min_duration_weeks: Optional[int] = None
    where: Optional[Dict[str, Any]] = None
    raw: Dict[str, Any] = field(default_factory=dict)


def _get_openai_client():
    if OpenAI is None:
        return None
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        return None
    return OpenAI(api_key=key)


def load_course_catalog_hints(project_root: Path) -> Dict[str, Any]:
    """Load authors, difficulties, durations from courses.csv for the LLM prompt."""
    path = project_root / "courses.csv"
    authors: set = set()
    difficulties: set = set()
    durations: set = set()
    if not path.exists():
        return {"authors": [], "difficulties": [], "durations": []}
    import csv

    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            authors.add((row.get("author") or "").strip())
            difficulties.add((row.get("difficulty") or "").strip())
            durations.add((row.get("duration") or "").strip())
    return {
        "authors": sorted(authors),
        "difficulties": sorted(difficulties),
        "durations": sorted(durations),
    }


def build_chroma_where(
    author: Optional[str],
    difficulty: Optional[str],
) -> Optional[Dict[str, Any]]:
    """Build ChromaDB `where` dict for author and/or difficulty (exact match)."""
    parts: List[Dict[str, Any]] = []
    if author:
        parts.append({"author": {"$eq": author}})
    if difficulty:
        parts.append({"difficulty": {"$eq": difficulty}})
    if not parts:
        return None
    if len(parts) == 1:
        return parts[0]
    return {"$and": parts}


def parse_duration_weeks(s: str) -> Tuple[int, int]:
    """Return (min_weeks, max_weeks) for strings like '8 weeks', '4-8 weeks'."""
    s = (s or "").strip().lower()
    nums = [int(x) for x in re.findall(r"\d+", s)]
    if not nums:
        return (0, 999)
    if len(nums) >= 2:
        return (min(nums), max(nums))
    return (nums[0], nums[0])


def filter_results_by_duration(
    results: Dict[str, Any],
    max_weeks: Optional[int],
    min_weeks: Optional[int],
) -> Dict[str, Any]:
    """Post-filter Chroma query results by parsed duration metadata."""
    if max_weeks is None and min_weeks is None:
        return results
    ids = results["ids"][0]
    docs = results["documents"][0]
    metas = results["metadatas"][0]
    dists = results["distances"][0]

    kept_ids, kept_docs, kept_metas, kept_dists = [], [], [], []
    for i, meta in enumerate(metas):
        dur = meta.get("duration") or ""
        low, high = parse_duration_weeks(dur)
        if max_weeks is not None and low > max_weeks:
            continue
        if min_weeks is not None and high < min_weeks:
            continue
        kept_ids.append(ids[i])
        kept_docs.append(docs[i])
        kept_metas.append(meta)
        kept_dists.append(dists[i])

    return {
        "ids": [kept_ids],
        "documents": [kept_docs],
        "metadatas": [kept_metas],
        "distances": [kept_dists],
    }


def _normalize_author(llm_author: str, known_authors: List[str]) -> Optional[str]:
    """Match LLM author string to a known CSV author (case-insensitive)."""
    if not llm_author or not known_authors:
        return None
    t = llm_author.strip()
    for a in known_authors:
        if a.lower() == t.lower():
            return a
    # Substring: "Kim" might not be unique — prefer full name
    t_low = t.lower()
    matches = [a for a in known_authors if t_low in a.lower() or a.lower() in t_low]
    if len(matches) == 1:
        return matches[0]
    return None


def _normalize_difficulty(val: Optional[str]) -> Optional[str]:
    if not val:
        return None
    v = val.strip()
    for cand in ("Beginner", "Intermediate", "Advanced"):
        if cand.lower() == v.lower():
            return cand
    return None


def classify_course_query(
    query: str,
    project_root: Path,
    model: str = "gpt-4o-mini",
) -> CourseQueryIntent:
    """
    Use an LLM to classify query intent and produce metadata filters + semantic query text.

    If OPENAI_API_KEY is missing, returns a passthrough intent (no where clause).
    """
    hints = load_course_catalog_hints(project_root)
    default = CourseQueryIntent(
        semantic_query=query,
        intent_types=["topic"],
        raw={},
    )

    client = _get_openai_client()
    if client is None:
        logger.warning("No OpenAI client; skipping LLM query intent classification.")
        return default

    system = """You classify user search queries for a programming/technical course catalog.
Each course has metadata: author (exact name), title, description (embedded), difficulty (Beginner | Intermediate | Advanced), duration (strings like "8 weeks", "4-8 weeks").

Return ONLY valid JSON with this shape:
{
  "intent_types": ["topic"] | ["author"] | ["difficulty"] | ["duration"] | or combinations like ["topic","author"],
  "author": string or null (must exactly match one of the known authors if set),
  "difficulty": "Beginner" | "Intermediate" | "Advanced" | null,
  "max_duration_weeks": integer or null (user wants courses no longer than this many weeks; use the UPPER bound of ranges),
  "min_duration_weeks": integer or null (user wants courses at least this many weeks),
  "semantic_query": string — text for vector search. Strip only what is redundant with metadata filters, but KEEP useful words from the user (e.g. "course", "class", subject hints). Do NOT replace the whole query with a vague phrase like "programming course" when the user gave richer wording — that hurts embedding similarity. If the query is only an author name, use a short phrase like "technical course" or the catalog domain.
}

Rules:
- If the user asks for a person by name (instructor), set intent_types to include "author" and set "author" to the best matching known author.
- If they ask beginner/intermediate/advanced, set difficulty.
- If they mention length (weeks, months, short, long), set max/min duration weeks (assume 4 weeks ≈ 1 month if needed).
- If the query is primarily about subject matter (Python, Kubernetes, …), intent_types should include "topic" and semantic_query should be rich in those terms.
"""

    user = f"""Known authors (use exact spelling when setting "author"):
{json.dumps(hints["authors"], indent=0)}

Known difficulties: {hints["difficulties"]}
Example durations in catalog: {hints["durations"][:12]}

User query: {query!r}
"""

    try:
        ensure_openai_traced_for_phoenix()
        resp = client.chat.completions.create(
            model=model,
            temperature=0,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            response_format={"type": "json_object"},
        )
        raw = json.loads(resp.choices[0].message.content or "{}")
    except Exception as e:
        logger.warning("LLM query intent failed: %s", e)
        return default

    intent_types = raw.get("intent_types") or ["topic"]
    if not isinstance(intent_types, list):
        intent_types = ["topic"]

    author = _normalize_author(raw.get("author") or "", hints["authors"])
    difficulty = _normalize_difficulty(raw.get("difficulty"))

    max_w = raw.get("max_duration_weeks")
    min_w = raw.get("min_duration_weeks")
    max_weeks = int(max_w) if max_w is not None else None
    min_weeks = int(min_w) if min_w is not None else None

    semantic = (raw.get("semantic_query") or "").strip() or query

    where = build_chroma_where(author, difficulty)

    return CourseQueryIntent(
        semantic_query=semantic,
        intent_types=intent_types,
        author=author,
        difficulty=difficulty,
        max_duration_weeks=max_weeks,
        min_duration_weeks=min_weeks,
        where=where,
        raw=raw,
    )
