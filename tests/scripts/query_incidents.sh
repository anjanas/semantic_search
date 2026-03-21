#!/bin/bash
# Query the ChromaDB courses collection from the command line.
# Usage: ./query_courses.sh "<query>" [collection_name] [n_results] [options]
#   query: Search query (required)
#   collection_name: "courses", "courses-o", "root-cause", or "architecture" (default: courses)
#   n_results: Number of results to return (default: 5)
#   --eval: Compute precision/recall if query exists in golden dataset
#   --rrf: Fuse results from courses and courses-o using Reciprocal Rank Fusion
#   --rerank: Re-rank with cross-encoder and filter by relevance (score >= 0.2)
#   --llm-filter: Use LLM to label results as relevant/irrelevant and filter
#   --boost-ecommerce: Expand query to boost ecommerce incident docs (root-cause only)
#   --boost-jira: Expand query to boost Jira docs (root-cause only)
#   --boost-slack: Expand query to boost Slack docs (root-cause only)

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# Repo root (parent of tests/)
ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
cd "$ROOT"

exec "$ROOT/.venv/bin/python" "$ROOT/src/courses/retrieval/query_courses_cli.py" "$@"
