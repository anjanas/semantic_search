#!/usr/bin/env python3
"""
Create and populate the architecture ChromaDB collection from docs/architecture/.
"""

import os
import sys
from pathlib import Path

_OP_ROOT = Path(__file__).resolve().parent.parent
PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(_OP_ROOT))

from dotenv import load_dotenv
load_dotenv(PROJECT_ROOT / ".env")

import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions

from src.courses.ingestion.chromadb_setup import get_chromadb_persist_dir
from architecture_data import load_architecture_docs


def create_architecture_collection(
    persist_directory: Path = None,
    embedding_model: str = "sentence-transformers",
):
    """Create the architecture collection and populate with docs from docs/architecture/."""
    persist_dir = persist_directory or get_chromadb_persist_dir()
    persist_dir.mkdir(parents=True, exist_ok=True)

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

    try:
        client.delete_collection("architecture")
    except Exception:
        pass

    collection = client.create_collection(
        name="architecture",
        embedding_function=embedding_fn,
        metadata={"description": "System architecture documentation"},
    )

    docs = load_architecture_docs()
    if not docs:
        print("No architecture docs found in docs/architecture/")
        return client

    ids = [d["id"] for d in docs]
    documents = [d["document"] for d in docs]
    metadatas = [d["metadata"] for d in docs]

    collection.add(ids=ids, documents=documents, metadatas=metadatas)

    print(f"ChromaDB architecture collection created at {persist_dir}")
    print(f"  Collection: architecture")
    print(f"  Documents: {len(docs)}")
    return client


if __name__ == "__main__":
    create_architecture_collection()
