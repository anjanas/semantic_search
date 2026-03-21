#!/usr/bin/env python3
"""
User personas for course search: bias embedding queries toward learner goals and level.

Alice: advanced AI/ML learner, prefers short, advanced courses.
Bob: beginner focused on JavaScript, CSS, and SQL.

The persona is applied by appending semantic hints to the vector search query (not to
golden-dataset evaluation strings).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass(frozen=True)
class Persona:
    """Search-time persona profile."""

    key: str
    label: str
    summary: str
    """Short natural-language description for UI / docs."""
    semantic_hints: str
    """Space-separated terms appended to the embedding query to steer retrieval."""


PERSONAS: Dict[str, Persona] = {
    "alice": Persona(
        key="alice",
        label="Alice",
        summary=(
            "Advanced learner in AI and machine learning; prefers short, intensive courses "
            "at advanced difficulty."
        ),
        semantic_hints=(
            "advanced artificial intelligence machine learning deep learning NLP "
            "expert rigorous intensive short condensed expert-level research MLOps"
        ),
    ),
    "bob": Persona(
        key="bob",
        label="Bob",
        summary=(
            "Beginner tech learner studying JavaScript, CSS, and SQL; prefers approachable "
            "foundational material."
        ),
        semantic_hints=(
            "beginner introductory javascript css sql web frontend database html "
            "fundamentals hands-on tutorial first steps"
        ),
    ),
}


def get_persona(name: Optional[str]) -> Optional[Persona]:
    """Resolve persona by key (case-insensitive)."""
    if not name or not str(name).strip():
        return None
    return PERSONAS.get(str(name).strip().lower())


def list_persona_keys() -> List[str]:
    return sorted(PERSONAS.keys())


def persona_embedding_suffix(persona_key: Optional[str]) -> str:
    """Text appended to the embedding query for Chroma (empty if no persona)."""
    p = get_persona(persona_key)
    return p.semantic_hints if p else ""
