#!/usr/bin/env python3
"""
Create and populate the root-cause ChromaDB collection from:
- ecommerce_incident_root_cause_report.pdf
- jira_report.csv
- notification_microservice.log
- slack_messages_report.csv
- docs/architecture/*.md
"""

import os
import sys
from pathlib import Path

_INGESTION_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(_INGESTION_DIR))

from dotenv import load_dotenv
load_dotenv(PROJECT_ROOT / ".env")

import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions

from src.courses.ingestion.chromadb_setup import get_chromadb_persist_dir
from root_cause_data import load_all_root_cause_data


def create_root_cause_collection(
    persist_directory: Path = None,
    embedding_model: str = "sentence-transformers",
):
    """Create the root-cause collection and populate with operations data.
    Uses sentence-transformers by default for local operation without API keys."""
    persist_dir = persist_directory or get_chromadb_persist_dir()
    persist_dir.mkdir(parents=True, exist_ok=True)

    # HuggingFace cache for sentence-transformers
    if embedding_model == "sentence-transformers" or (
        embedding_model is None and not os.getenv("OPENAI_API_KEY")
    ):
        cache_dir = PROJECT_ROOT / "data" / ".cache" / "huggingface"
        cache_dir.mkdir(parents=True, exist_ok=True)
        os.environ.setdefault("HF_HOME", str(cache_dir))
        os.environ.setdefault("TRANSFORMERS_CACHE", str(cache_dir))

    use_openai = (
        embedding_model == "openai"
        or (embedding_model is None and os.getenv("OPENAI_API_KEY"))
    )
    if use_openai:
        embedding_fn = embedding_functions.OpenAIEmbeddingFunction(
            model_name="text-embedding-3-small",
            api_key=os.getenv("OPENAI_API_KEY"),
        )
    else:
        embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2",
        )

    client = chromadb.PersistentClient(
        path=str(persist_dir),
        settings=Settings(anonymized_telemetry=False),
    )

    # Delete existing to allow re-creation with different embedding model
    try:
        client.delete_collection("root-cause")
    except Exception:
        pass

    collection = client.create_collection(
        name="root-cause",
        embedding_function=embedding_fn,
        metadata={"description": "Root cause analysis: ecommerce incident, Jira, notification logs, Slack, architecture docs"},
    )

    docs = load_all_root_cause_data()
    if not docs:
        print("No root-cause data found.")
        return client

    ids = [d["id"] for d in docs]
    documents = [d["document"] for d in docs]
    metadatas = [d["metadata"] for d in docs]

    collection.add(ids=ids, documents=documents, metadatas=metadatas)

    print(f"ChromaDB root-cause collection created at {persist_dir}")
    print(f"  Collection: root-cause")
    print(f"  Documents: {len(docs)}")
    by_source = {}
    for d in docs:
        s = d["metadata"].get("source", "unknown")
        by_source[s] = by_source.get(s, 0) + 1
    for k, v in sorted(by_source.items()):
        print(f"    - {k}: {v}")

    return client


if __name__ == "__main__":
    create_root_cause_collection()
