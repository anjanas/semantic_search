#!/usr/bin/env python3
"""
Load architecture documentation for semantic search.
Supports .md and .txt files in docs/architecture/.
"""

import re
from pathlib import Path
from typing import List, Dict, Any, Optional

# This file lives at src/operation-incidents/
PROJECT_ROOT = Path(__file__).resolve().parents[2]
ARCH_DIR = PROJECT_ROOT / "docs" / "architecture"


def load_architecture_docs(docs_dir: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Load architecture docs from markdown and text files.
    Chunks by section (## headers) for better retrieval granularity."""
    path = docs_dir or ARCH_DIR
    if not path.exists():
        return []

    docs = []
    doc_id = 0
    for file_path in sorted(path.glob("**/*.md")) + sorted(path.glob("**/*.txt")):
        if not file_path.is_file():
            continue
        text = file_path.read_text(encoding="utf-8", errors="ignore")
        # Split by ## headers; first chunk may be intro before any header
        sections = re.split(r"\n##\s+", text)
        title = file_path.stem.replace("-", " ").replace("_", " ").title()
        for section in sections:
            section = section.strip()
            if len(section) < 30:
                continue
            # First line may be the section header
            lines = section.split("\n")
            header = lines[0].strip() if lines else ""
            content = "\n".join(lines[1:]).strip() if len(lines) > 1 else section
            doc_text = f"{header}\n{content}" if header != content else section
            doc_text = doc_text[:2000]
            docs.append({
                "id": f"arch_{doc_id}",
                "document": doc_text,
                "metadata": {
                    "source": "architecture",
                    "file": file_path.name,
                    "doc": title,
                },
            })
            doc_id += 1

    return docs
