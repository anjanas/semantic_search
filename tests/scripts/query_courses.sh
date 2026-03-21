#!/bin/bash
# Query the ChromaDB courses collection from the command line.
# Usage: ./query_courses.sh "<query>" [collection_name] [n_results] [options]
#   query: Search query (required)
#   collection_name: "courses" or "courses-o" (default: courses). Use --rrf to fuse both.
#   n_results: Number of results to return (default: 5)
#   --eval: Compute precision/recall if query exists in golden dataset
#   --rrf: Fuse results from courses and courses-o using Reciprocal Rank Fusion
#   --rerank: Re-rank with cross-encoder and filter by relevance (score >= 0.2)
#   --llm-filter: Use LLM to label results as relevant/irrelevant and filter
#   --llm-intent: Classify query with LLM; apply metadata where (author, difficulty) + duration filter
#   --persona alice|bob: Bias embeddings toward that learner profile (advanced AI/ML vs beginner JS/CSS/SQL)

set -e

# Second positional arg is collection name (default in Python: courses). Skip when absent or when flags come first.
if [[ -n "${2:-}" && "${2:0:1}" != "-" ]]; then
  if [[ "$2" != "courses" && "$2" != "courses-o" ]]; then
    echo "query_courses.sh: second argument must be collection name 'courses' or 'courses-o' (got: $2)." >&2
    echo "Use tests/scripts/query_incidents.sh for root-cause or architecture. Use --rrf to fuse courses + courses-o." >&2
    exit 1
  fi
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# Repo root (parent of tests/)
ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
cd "$ROOT"

exec "$ROOT/.venv/bin/python" "$ROOT/src/courses/retrieval/query_courses_cli.py" "$@"
