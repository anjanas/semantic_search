#!/usr/bin/env python3
"""
LLM-based relevance filtering for retrieval results.
Uses an LLM to label each result as relevant/irrelevant and filters accordingly.
"""

import json
import re
from typing import Any, Dict, List, Optional

from src.phoenix_llm_instrumentation import ensure_openai_traced_for_phoenix

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None


def _get_client() -> Optional["OpenAI"]:
    import os
    if OpenAI is None:
        return None
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return None
    return OpenAI(api_key=api_key)


def filter_by_llm(
    query: str,
    ids: List[str],
    documents: List[str],
    metadatas: List[dict],
    distances: List[float],
    model: str = "gpt-4o-mini",
    top_k: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Use an LLM to label each document as relevant/irrelevant to the query.
    Returns only documents the LLM judges as relevant.
    """
    if not documents:
        return {
            "ids": [[]],
            "metadatas": [[]],
            "documents": [[]],
            "distances": [[]],
        }

    client = _get_client()
    if client is None:
        # No OpenAI key: return all results unfiltered
        result = {
            "ids": [ids],
            "metadatas": [metadatas],
            "documents": [documents],
            "distances": [distances],
        }
        if top_k:
            result = {k: [v[:top_k]] for k, v in result.items()}
        return result

    # Build prompt: list documents and ask for JSON array of relevance
    doc_lines = []
    for i, doc in enumerate(documents, 1):
        # Truncate long documents to avoid token limits
        doc_preview = (doc[:800] + "...") if len(doc) > 800 else doc
        doc_lines.append(f"{i}. {doc_preview}")

    prompt = f"""You are a relevance judge for a course search system. For each document below, determine if it is RELEVANT to the user's query. A document is relevant if it would help answer the query or match what the user is looking for.

Query: {query}

Documents (numbered):
{chr(10).join(doc_lines)}

Respond with ONLY a JSON array of true/false in the same order as the documents. Example: [true, false, true]
"""

    try:
        ensure_openai_traced_for_phoenix()
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
        )
        content = response.choices[0].message.content.strip()
    except Exception as e:
        # On error, return all results unfiltered
        result = {
            "ids": [ids],
            "metadatas": [metadatas],
            "documents": [documents],
            "distances": [distances],
        }
        if top_k:
            result = {k: [v[:top_k]] for k, v in result.items()}
        return result

    # Parse JSON array from response (handle markdown code blocks)
    content = re.sub(r"^```\w*\n?", "", content)
    content = re.sub(r"\n?```$", "", content)
    content = content.strip()

    try:
        labels = json.loads(content)
    except json.JSONDecodeError:
        # Parse failed: return all results
        result = {
            "ids": [ids],
            "metadatas": [metadatas],
            "documents": [documents],
            "distances": [distances],
        }
        if top_k:
            result = {k: [v[:top_k]] for k, v in result.items()}
        return result

    if not isinstance(labels, list) or len(labels) != len(documents):
        result = {
            "ids": [ids],
            "metadatas": [metadatas],
            "documents": [documents],
            "distances": [distances],
        }
        if top_k:
            result = {k: [v[:top_k]] for k, v in result.items()}
        return result

    # Filter to relevant only
    kept_indices = [i for i, lbl in enumerate(labels) if lbl is True]
    if not kept_indices and top_k:
        # Fallback: keep top_k by original order
        kept_indices = list(range(min(top_k, len(documents))))

    if top_k is not None:
        kept_indices = kept_indices[:top_k]

    return {
        "ids": [[ids[i] for i in kept_indices]],
        "metadatas": [[metadatas[i] for i in kept_indices]],
        "documents": [[documents[i] for i in kept_indices]],
        "distances": [[distances[i] for i in kept_indices]],
    }
