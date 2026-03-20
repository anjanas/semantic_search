#!/usr/bin/env python3
"""
Cross-encoder re-ranking to filter irrelevant retrieval results.
"""

import os
from pathlib import Path
from typing import Any, Dict, List, Optional

root = Path(__file__).resolve().parent.parent
# Use project-local HuggingFace cache
_cache = root / "data" / ".cache" / "huggingface"
_cache.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("HF_HOME", str(_cache))
os.environ.setdefault("TRANSFORMERS_CACHE", str(_cache))

_CROSS_ENCODER = None


def _get_cross_encoder(model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"):
    """Lazy-load cross-encoder model."""
    global _CROSS_ENCODER
    if _CROSS_ENCODER is None:
        from sentence_transformers import CrossEncoder
        import torch.nn as nn
        _CROSS_ENCODER = CrossEncoder(
            model_name,
            activation_fn=nn.Sigmoid(),
        )
    return _CROSS_ENCODER


def rerank_with_cross_encoder(
    query: str,
    ids: List[str],
    documents: List[str],
    metadatas: List[dict],
    distances: List[float],
    score_threshold: float = 0.2,
    top_k: Optional[int] = None,
    model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2",
) -> Dict[str, Any]:
    """
    Re-rank and filter results using a cross-encoder.
    Keeps only documents with relevance score >= score_threshold.
    Returns ChromaDB-style result dict.
    """
    if not documents:
        return {
            "ids": [[]],
            "metadatas": [[]],
            "documents": [[]],
            "distances": [[]],
        }

    model = _get_cross_encoder(model_name)
    pairs = [(query, doc) for doc in documents]
    scores = model.predict(pairs)

    # Filter by threshold and sort by score descending
    kept = [
        (i, s)
        for i, s in enumerate(scores)
        if s >= score_threshold
    ]
    kept.sort(key=lambda x: x[1], reverse=True)
    # Fallback: if none pass threshold, take top_k by score anyway (avoid empty results)
    if not kept and top_k:
        kept = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)[:top_k]
    elif top_k is not None:
        kept = kept[:top_k]

    indices = [k[0] for k in kept]
    kept_scores = [k[1] for k in kept]

    return {
        "ids": [[ids[i] for i in indices]],
        "metadatas": [[metadatas[i] for i in indices]],
        "documents": [[documents[i] for i in indices]],
        "distances": [[distances[i] for i in indices]],
        "rerank_scores": [kept_scores],
    }
