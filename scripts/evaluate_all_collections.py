#!/usr/bin/env python3
"""
Compute precision and recall for all queries in the courses golden dataset,
for both 'courses' and 'courses-o' collections.
"""

import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root))

from dotenv import load_dotenv
load_dotenv(root / ".env")

from src.evaluate_retrieval import evaluate


def main():
    n_results = int(sys.argv[1]) if len(sys.argv) > 1 else 10

    print("Evaluating golden dataset across all collections")
    print("=" * 60)

    results = {}
    for collection in ["courses", "courses-o"]:
        print(f"\nEvaluating {collection}...")
        metrics = evaluate(collection_name=collection, n_results=n_results)
        results[collection] = metrics

    print("\nEvaluating courses+courses-o (RRF)...")
    metrics = evaluate(collection_name="courses", n_results=n_results, use_rrf=True)
    results["courses+o (RRF)"] = metrics

    # Summary table
    print("\n" + "=" * 60)
    print("SUMMARY (n_results={})".format(n_results))
    print("=" * 60)
    print(f"{'Collection':<22} {'Precision':>10} {'Recall':>10} {'F1':>10} {'Queries':>8}")
    print("-" * 62)
    for name in ["courses", "courses-o", "courses+o (RRF)"]:
        m = results[name]
        print(f"{name:<22} {m['macro_precision']:>10.4f} {m['macro_recall']:>10.4f} "
              f"{m['macro_f1']:>10.4f} {m['n_queries']:>8}")

    print(f"\nGolden dataset: {root / 'tests' / 'data' / 'courses_golden_dataset.csv'}")


if __name__ == "__main__":
    main()
