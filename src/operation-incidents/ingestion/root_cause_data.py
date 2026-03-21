#!/usr/bin/env python3
"""
Load root-cause data from ecommerce incident report, Jira, and notification log.
"""

import csv
import re
from pathlib import Path
from typing import List, Dict, Any, Optional

# This file lives at src/operation-incidents/ingestion/
PROJECT_ROOT = Path(__file__).resolve().parents[3]
OPS_DIR = PROJECT_ROOT / "tests" / "data" / "operations"


def _extract_pdf_text(pdf_path: Path) -> str:
    """Extract text from PDF using pypdf."""
    try:
        from pypdf import PdfReader
    except ImportError:
        raise ImportError("pypdf required for PDF extraction. Run: pip install pypdf")
    reader = PdfReader(str(pdf_path))
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def load_ecommerce_incident(pdf_path: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Load ecommerce incident root cause report, chunked by section."""
    path = pdf_path or OPS_DIR / "ecommerce_incident_root_cause_report.pdf"
    if not path.exists():
        return []
    text = _extract_pdf_text(path)
    # Remove page markers
    text = re.sub(r"--\s*\d+\s+of\s+\d+\s*--", "", text)
    # Split into sections by double newlines or section-like headers
    raw_sections = re.split(r"\n\s*\n+", text)
    sections = []
    for s in raw_sections:
        s = " ".join(s.split()).strip()
        if len(s) >= 30:
            sections.append(s)

    docs = []
    for i, section in enumerate(sections):
        docs.append({
            "id": f"ecommerce_incident_{i}",
            "document": section[:2000],
            "metadata": {
                "source": "ecommerce_incident",
                "file": "ecommerce_incident_root_cause_report.pdf",
            },
        })
    return docs


def load_jira_report(csv_path: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Load Jira issues as documents."""
    path = csv_path or OPS_DIR / "jira_report.csv"
    if not path.exists():
        return []
    docs = []
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader):
            text = f"{row.get('Key', '')}: {row.get('Summary', '')} | Type: {row.get('Type', '')} | " \
                   f"Status: {row.get('Status', '')} | Priority: {row.get('Priority', '')} | " \
                   f"Assignee: {row.get('Assignee', '')} | Labels: {row.get('Labels', '')}"
            docs.append({
                "id": f"jira_{row.get('Key', i)}",
                "document": text,
                "metadata": {
                    "source": "jira",
                    "file": "jira_report.csv",
                    "key": row.get("Key", ""),
                    "type": row.get("Type", ""),
                    "status": row.get("Status", ""),
                    "priority": row.get("Priority", ""),
                },
            })
    return docs


def load_notification_log(log_path: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Load notification microservice log entries as documents."""
    path = log_path or OPS_DIR / "notification_microservice.log"
    if not path.exists():
        return []
    docs = []
    with open(path, "r", encoding="utf-8") as f:
        for i, line in enumerate(f):
            line = line.strip()
            if not line:
                continue
            # Parse: timestamp LEVEL [service] message
            level = "INFO"
            if "ERROR" in line:
                level = "ERROR"
            elif "WARN" in line:
                level = "WARN"
            docs.append({
                "id": f"notification_log_{i}",
                "document": line[:1000],
                "metadata": {
                    "source": "notification_log",
                    "file": "notification_microservice.log",
                    "level": level,
                },
            })
    return docs


def load_slack_messages(csv_path: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Load Slack messages as documents."""
    path = csv_path or OPS_DIR / "slack_messages_report.csv"
    if not path.exists():
        return []
    docs = []
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader):
            text = f"[{row.get('channel', '')}] {row.get('user', '')}: {row.get('message', '')}"
            docs.append({
                "id": f"slack_{i}",
                "document": text[:1000],
                "metadata": {
                    "source": "slack",
                    "file": "slack_messages_report.csv",
                    "channel": row.get("channel", ""),
                    "user": row.get("user", ""),
                },
            })
    return docs


def load_architecture_docs(docs_dir: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Load architecture docs from docs/architecture/ (chunked by ## headers)."""
    path = docs_dir or PROJECT_ROOT / "docs" / "architecture"
    if not path.exists():
        return []
    docs = []
    doc_id = 0
    for file_path in sorted(path.glob("**/*.md")) + sorted(path.glob("**/*.txt")):
        if not file_path.is_file():
            continue
        text = file_path.read_text(encoding="utf-8", errors="ignore")
        sections = re.split(r"\n##\s+", text)
        title = file_path.stem.replace("-", " ").replace("_", " ").title()
        for section in sections:
            section = section.strip()
            if len(section) < 30:
                continue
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


def load_all_root_cause_data() -> List[Dict[str, Any]]:
    """Load and merge all root-cause data sources."""
    docs = []
    docs.extend(load_ecommerce_incident())
    docs.extend(load_jira_report())
    docs.extend(load_notification_log())
    docs.extend(load_slack_messages())
    docs.extend(load_architecture_docs())
    return docs
