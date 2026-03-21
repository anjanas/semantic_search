#!/usr/bin/env python3
"""
Create and populate a ChromaDB vector database for semantic search.
Uses the courses dataset - stores title, author, and description for embedding.
"""

import csv
import os
from pathlib import Path
from typing import List, Optional, Union, Any, Dict

import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions


def get_project_root() -> Path:
    """Project root (parent of src/). This file lives at src/courses/ingestion/."""
    return Path(__file__).resolve().parents[3]


def get_chromadb_persist_dir() -> Path:
    """Default persistent ChromaDB directory."""
    return get_project_root() / "db" / "chromadb"


def load_courses_for_chromadb(courses_path: Path) -> List[dict]:
    """Load courses from CSV, using short description for embedding."""
    courses = []
    with open(courses_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Use first 500 chars of description for embedding (avoid token limits)
            desc = (row.get("description", "") or "")[:500]
            text = f"{row['title']} by {row['author']}. {desc}"
            courses.append({
                "id": f"course_{len(courses)}",
                "document": text,
                "metadata": {
                    "title": row["title"],
                    "author": row["author"],
                    "duration": row["duration"],
                    "difficulty": row["difficulty"],
                },
            })
    return courses


def create_chromadb(
    persist_directory: Optional[Union[str, Path]] = None,
    collection_name: str = "courses",
    courses_csv_path: Optional[Union[str, Path]] = None,
    embedding_model: Optional[str] = None,
):
    """
    Create a ChromaDB instance, add courses collection, and populate with data.
    
    Args:
        persist_directory: Where to store the database. Default: db/chromadb
        collection_name: Name of the collection
        courses_csv_path: Path to courses.csv. Default: courses.csv in project root
        embedding_model: "openai" or "sentence-transformers". If None, uses OpenAI when
            OPENAI_API_KEY is set, else sentence-transformers.
    """
    root = get_project_root()
    persist_dir = Path(persist_directory or get_chromadb_persist_dir())
    persist_dir.mkdir(parents=True, exist_ok=True)
    
    courses_path = Path(courses_csv_path or root / "courses.csv")
    if not courses_path.exists():
        raise FileNotFoundError(
            f"Courses file not found: {courses_path}. "
            "Run: python src/create_courses_dataset.py first."
        )
    
    # Initialize ChromaDB with persistent storage
    client = chromadb.PersistentClient(
        path=str(persist_dir),
        settings=Settings(anonymized_telemetry=False),
    )
    
    # For sentence-transformers: use project-local cache to avoid permission issues
    if embedding_model == "sentence-transformers" or (
        embedding_model is None and not os.getenv("OPENAI_API_KEY")
    ):
        cache_dir = root / "data" / ".cache" / "huggingface"
        cache_dir.mkdir(parents=True, exist_ok=True)
        os.environ.setdefault("HF_HOME", str(cache_dir))
        os.environ.setdefault("TRANSFORMERS_CACHE", str(cache_dir))
    
    # Select embedding model: explicit override or auto-detect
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
            model_name="all-MiniLM-L6-v2"
        )
    
    # Get or create collection
    collection = client.get_or_create_collection(
        name=collection_name,
        embedding_function=embedding_fn,
        metadata={"description": "Technical and programming courses"},
    )
    
    # Load and add documents
    courses = load_courses_for_chromadb(courses_path)
    if not courses:
        print("No courses found in CSV.")
        return client
    
    # ChromaDB add expects separate lists
    ids = [c["id"] for c in courses]
    documents = [c["document"] for c in courses]
    metadatas = [c["metadata"] for c in courses]
    
    collection.add(ids=ids, documents=documents, metadatas=metadatas)
    
    print(f"ChromaDB created at {persist_dir}")
    print(f"  Collection: {collection_name}")
    print(f"  Documents: {len(courses)}")
    
    return client


def apply_rrf(
    result_lists: List[Dict[str, Any]],
    k: int = 60,
    n_results: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Apply Reciprocal Rank Fusion (RRF) to merge multiple ranking lists.
    RRF_score(d) = sum over all rankers of 1/(k + rank(d))
    """
    rrf_scores: Dict[str, float] = {}
    doc_by_id: Dict[str, Dict[str, Any]] = {}

    for results in result_lists:
        ids = results.get("ids", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        documents = results.get("documents", [[]])[0]
        distances = results.get("distances", [[]])[0]

        for rank, (doc_id, meta, doc, dist) in enumerate(
            zip(ids, metadatas, documents, distances), start=1
        ):
            rrf_scores[doc_id] = rrf_scores.get(doc_id, 0.0) + 1.0 / (k + rank)
            if doc_id not in doc_by_id:
                doc_by_id[doc_id] = {
                    "id": doc_id,
                    "metadata": meta,
                    "document": doc,
                    "distance": dist,
                }

    # Sort by RRF score descending, take top n_results
    sorted_ids = sorted(
        rrf_scores.keys(),
        key=lambda x: rrf_scores[x],
        reverse=True,
    )
    if n_results is not None:
        sorted_ids = sorted_ids[:n_results]

    fused_ids = [doc_by_id[i]["id"] for i in sorted_ids]
    fused_metadatas = [doc_by_id[i]["metadata"] for i in sorted_ids]
    fused_documents = [doc_by_id[i]["document"] for i in sorted_ids]
    fused_distances = [doc_by_id[i]["distance"] for i in sorted_ids]

    return {
        "ids": [fused_ids],
        "metadatas": [fused_metadatas],
        "documents": [fused_documents],
        "distances": [fused_distances],
    }


def _where_clause_constrains_author(where: Optional[Dict[str, Any]]) -> bool:
    """True if Chroma where clause filters on author (possibly under $and/$or)."""
    if not where or not isinstance(where, dict):
        return False
    if "author" in where:
        return True
    for key in ("$and", "$or"):
        if key in where and isinstance(where[key], list):
            if any(_where_clause_constrains_author(w) for w in where[key] if isinstance(w, dict)):
                return True
    return False


def _filter_by_distance(
    ids: List[str],
    documents: List[str],
    metadatas: List[dict],
    distances: List[float],
    max_distance: float,
    top_k: Optional[int] = None,
) -> Dict[str, Any]:
    """Filter results to those with distance <= max_distance."""
    kept = [
        (d, doc, m, dist)
        for d, doc, m, dist in zip(ids, documents, metadatas, distances)
        if dist <= max_distance
    ]
    if top_k is not None:
        kept = kept[:top_k]
    if not kept:
        return {"ids": [[]], "metadatas": [[]], "documents": [[]], "distances": [[]]}
    return {
        "ids": [[k[0] for k in kept]],
        "documents": [[k[1] for k in kept]],
        "metadatas": [[k[2] for k in kept]],
        "distances": [[k[3] for k in kept]],
    }


def query_courses(
    client: chromadb.PersistentClient,
    query_text: str,
    n_results: int = 5,
    collection_name: str = "courses",
    collections: Optional[List[str]] = None,
    rrf_k: int = 60,
    rerank: bool = False,
    rerank_threshold: float = 0.2,
    llm_filter: bool = False,
    max_distance: Optional[float] = 0.8,  # None to disable
    llm_intent: bool = False,
    intent_fallback: bool = True,
    intent_report: Optional[Dict[str, Any]] = None,
    persona_query_suffix: Optional[str] = None,
):
    """
    Query the courses collection(s) by semantic similarity.
    When collections is a list of 2+ names, queries each and fuses results with RRF.
    When rerank=True, applies cross-encoder re-ranking and filters by score threshold.
    When llm_filter=True, uses an LLM to label results as relevant/irrelevant and filters.
    When max_distance is set, drops results with distance > max_distance.
    When llm_intent=True, uses an LLM to classify the query and applies Chroma metadata
    `where` filters (author, difficulty) plus optional duration post-filtering.
    When persona_query_suffix is set, it is appended to the embedding query (after any
    LLM semantic_query) to steer retrieval toward a learner persona.
    """
    from src.courses.retrieval.query_intent import (
        classify_course_query,
        filter_results_by_duration,
    )

    original_query = query_text
    intent = None
    where_clause: Optional[Dict[str, Any]] = None
    duration_max: Optional[int] = None
    duration_min: Optional[int] = None

    if llm_intent:
        intent = classify_course_query(query_text, get_project_root())
        query_text = intent.semantic_query
        where_clause = intent.where
        duration_max = intent.max_duration_weeks
        duration_min = intent.min_duration_weeks
        if intent_report is not None:
            intent_report.update(
                {
                    "intent_types": intent.intent_types,
                    "semantic_query": intent.semantic_query,
                    "where": intent.where,
                    "author": intent.author,
                    "difficulty": intent.difficulty,
                    "max_duration_weeks": intent.max_duration_weeks,
                    "min_duration_weeks": intent.min_duration_weeks,
                    "raw": intent.raw,
                }
            )

    if persona_query_suffix and str(persona_query_suffix).strip():
        query_text = f"{query_text} {persona_query_suffix.strip()}".strip()
        if intent_report is not None:
            intent_report["persona_query_suffix"] = persona_query_suffix.strip()

    # Fetch more candidates when filtering (4x to allow filtering)
    has_persona = bool(persona_query_suffix and str(persona_query_suffix).strip())
    fetch_n = n_results * 4 if (
        rerank or llm_filter or max_distance is not None or llm_intent or has_persona
    ) else n_results

    def _run_query(where: Optional[dict]) -> Dict[str, Any]:
        kwargs = dict(
            query_texts=[query_text],
            n_results=fetch_n,
            include=["documents", "metadatas", "distances"],
        )
        if where:
            kwargs["where"] = where

        if collections and len(collections) >= 2:
            result_lists = []
            for coll in collections:
                coll_obj = client.get_collection(name=coll)
                result_lists.append(coll_obj.query(**kwargs))
            return apply_rrf(result_lists, k=rrf_k, n_results=fetch_n)
        coll = collection_name if not collections else collections[0]
        collection = client.get_collection(name=coll)
        return collection.query(**kwargs)

    results = _run_query(where_clause)

    if (
        intent_fallback
        and where_clause
        and results.get("ids")
        and len(results["ids"][0]) == 0
    ):
        results = _run_query(None)

    if intent is not None and (duration_max is not None or duration_min is not None):
        results = filter_results_by_duration(results, duration_max, duration_min)

    # Author (or author+difficulty) metadata filters already narrow to a few rows; the LLM
    # often sets a generic semantic_query ("programming course") whose embedding distance to
    # those documents can exceed the default threshold — dropping all hits. Skip distance
    # filtering when the where clause includes author.
    effective_max_distance = max_distance
    if llm_intent and where_clause is not None and _where_clause_constrains_author(where_clause):
        effective_max_distance = None

    if effective_max_distance is not None:
        results = _filter_by_distance(
            ids=results["ids"][0],
            documents=results["documents"][0],
            metadatas=results["metadatas"][0],
            distances=results["distances"][0],
            max_distance=effective_max_distance,
            top_k=n_results,
        )

    if rerank:
        from src.rerank import rerank_with_cross_encoder
        results = rerank_with_cross_encoder(
            query=original_query,
            ids=results["ids"][0],
            documents=results["documents"][0],
            metadatas=results["metadatas"][0],
            distances=results["distances"][0],
            score_threshold=rerank_threshold,
            top_k=n_results,
        )

    if llm_filter:
        from src.llm_filter import filter_by_llm
        results = filter_by_llm(
            query=original_query,
            ids=results["ids"][0],
            documents=results["documents"][0],
            metadatas=results["metadatas"][0],
            distances=results["distances"][0],
            top_k=n_results,
        )

    # Cap to n_results (Chroma may return fetch_n = 4x when distance filter was skipped)
    if results.get("ids") and results["ids"][0] and len(results["ids"][0]) > n_results:
        n = n_results
        results["ids"] = [results["ids"][0][:n]]
        results["documents"] = [results["documents"][0][:n]]
        results["metadatas"] = [results["metadatas"][0][:n]]
        results["distances"] = [results["distances"][0][:n]]
        if results.get("rerank_scores") and results["rerank_scores"][0]:
            results["rerank_scores"] = [results["rerank_scores"][0][:n]]

    return results


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    client = create_chromadb()
    
    # Create courses-o collection with all-MiniLM-L6-v2
    print("\n--- Creating courses-o with all-MiniLM-L6-v2 ---")
    create_chromadb(
        collection_name="courses-o",
        embedding_model="sentence-transformers",
    )
    
    # Example query on courses-o
    print("\nExample query on courses-o: 'Python for data analysis'")
    results = query_courses(
        client, "Python for data analysis", n_results=3, collection_name="courses-o"
    )
    for i, (doc, meta, dist) in enumerate(
        zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ),
        1,
    ):
        print(f"  {i}. {meta['title']} by {meta['author']} (distance: {dist:.3f})")
