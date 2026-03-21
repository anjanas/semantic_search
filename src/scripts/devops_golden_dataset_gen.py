#!/usr/bin/env python3
"""
Build a golden Q&A dataset from tests/data/devops_incident_response_train_rows.json
(Hugging Face datasets-server rows API export).

Output: tests/data/golden_datasets/devops_incidents_golden_dataset.csv
Columns: incident_id, category, query_type, query, answer
"""

from __future__ import annotations

import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "tests" / "data" / "devops_incident_response_train_rows.json"
OUT = ROOT / "tests" / "data" / "golden_datasets" / "devops_incidents_golden_dataset.csv"


def build_qa_pairs(row: dict) -> list[tuple[str, str, str]]:
    """
    Returns list of (query_type, query, answer) for one incident row.
    incident_id and category added when writing CSV.
    """
    iid = row["incident_id"]
    title = row["title"]
    category = row["category"]
    severity = row["severity"]
    environment = row["environment"]
    description = row["description"]
    symptoms = row.get("symptoms") or []
    root_cause = row["root_cause"]
    resolution_steps = row.get("resolution_steps") or []
    prevention = row.get("prevention_measures") or []
    impact = row.get("impact") or ""
    ttd = row.get("time_to_detect") or ""
    ttr = row.get("time_to_resolve") or ""
    tags = row.get("tags") or []

    def numbered(items: list[str]) -> str:
        return "\n".join(f"{n}. {x}" for n, x in enumerate(items, 1))

    pairs: list[tuple[str, str, str]] = []

    # 1) Root cause (explicit id)
    pairs.append(
        (
            "root_cause",
            f"What was the root cause of incident {iid} ({title})?",
            root_cause.strip(),
        )
    )

    # 2) Resolution steps
    pairs.append(
        (
            "resolution",
            f"What steps were taken to resolve incident {iid}?",
            numbered(resolution_steps) if resolution_steps else root_cause.strip(),
        )
    )

    # 3) Scenario-style (no id): diagnosis from symptoms + environment
    sym_preview = "; ".join(symptoms[:3]) if symptoms else description[:200]
    pairs.append(
        (
            "diagnosis",
            f"In {environment}, we see: {sym_preview}. What is the most likely root cause?",
            root_cause.strip(),
        )
    )

    # 4) Prevention
    pairs.append(
        (
            "prevention",
            f"What prevention measures were recommended after {title}?",
            numbered(prevention) if prevention else "Not specified.",
        )
    )

    # 5) Impact / SLO-style
    pairs.append(
        (
            "impact",
            f"What was the impact of the {severity} incident {iid}?",
            f"Impact: {impact}\nTime to detect: {ttd}\nTime to resolve: {ttr}",
        )
    )

    # 6) Category / tech retrieval
    tech = ", ".join(tags[:5]) if tags else category
    pairs.append(
        (
            "summary",
            f"Give a one-paragraph summary of incident {iid} including category ({category}), environment ({environment}), and key technologies ({tech}).",
            f"Title: {title}\nCategory: {category}\nEnvironment: {environment}\nSeverity: {severity}\nDescription: {description}\nRoot cause: {root_cause}",
        )
    )

    return [(qt, q, a) for qt, q, a in pairs]


def main() -> None:
    if not SRC.exists():
        raise FileNotFoundError(f"Missing source JSON: {SRC}")

    with open(SRC, encoding="utf-8") as f:
        payload = json.load(f)

    rows_data = [item["row"] for item in payload.get("rows", [])]

    OUT.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = ["incident_id", "category", "query_type", "query", "answer"]
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for row in rows_data:
            iid = row["incident_id"]
            category = row["category"]
            for query_type, query, answer in build_qa_pairs(row):
                w.writerow(
                    {
                        "incident_id": iid,
                        "category": category,
                        "query_type": query_type,
                        "query": query,
                        "answer": answer,
                    }
                )

    n = len(rows_data) * 6  # 6 question types per incident
    print(f"Wrote {OUT} ({n} rows from {len(rows_data)} incidents)")


if __name__ == "__main__":
    main()
