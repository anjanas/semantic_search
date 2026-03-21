#!/usr/bin/env python3
"""
Rebuild the ChromaDB `courses` collection from project-root courses.csv.

Deletes the existing `courses` collection then runs create_chromadb (same embedding
rules as default: OpenAI if OPENAI_API_KEY is set, else sentence-transformers).

Usage (from repo root):
  PYTHONPATH=. python src/courses/ingestion/reload_courses_collection.py

To also rebuild `courses-o`, run create_chromadb separately or use chromadb_setup __main__.
"""

from pathlib import Path

from dotenv import load_dotenv

from src.courses.ingestion.chromadb_setup import create_chromadb, get_chromadb_persist_dir


def main() -> None:
    load_dotenv(Path(__file__).resolve().parents[3] / ".env")
    import chromadb
    from chromadb.config import Settings

    persist = str(get_chromadb_persist_dir())
    client = chromadb.PersistentClient(path=persist, settings=Settings(anonymized_telemetry=False))
    try:
        client.delete_collection("courses")
        print("Deleted collection: courses")
    except Exception as e:
        print("Note (delete courses):", e)

    create_chromadb(collection_name="courses")
    print("Reload complete.")


if __name__ == "__main__":
    main()
