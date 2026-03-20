#!/usr/bin/env python3
"""
Arize Phoenix / OpenTelemetry instrumentation for OpenAI calls.

Enable with:
  export PHOENIX_INSTRUMENT_LLM=1
  export PHOENIX_COLLECTOR_ENDPOINT=http://127.0.0.1:6006/v1/traces
  # optional: PHOENIX_PROJECT_NAME=semantic_search

Run a local collector UI (example):
  pip install arize-phoenix
  phoenix serve

See: https://docs.arize.com/phoenix/integrations/llm-providers/openai/openai-tracing
"""

import logging
import os
import threading
from typing import Optional

logger = logging.getLogger(__name__)

_instrumentation_lock = threading.Lock()
_registered: bool = False


def is_phoenix_llm_tracing_enabled() -> bool:
    return os.getenv("PHOENIX_INSTRUMENT_LLM", "").strip().lower() in (
        "1",
        "true",
        "yes",
        "on",
    )


def ensure_openai_traced_for_phoenix() -> Optional[str]:
    """
    If PHOENIX_INSTRUMENT_LLM is set, register Phoenix OTEL with OpenInference OpenAI auto-instrumentation.
    Safe to call multiple times (no-op after first success).

    Returns:
        None on success or when tracing disabled; error message string on failure.
    """
    global _registered
    if not is_phoenix_llm_tracing_enabled():
        return None

    with _instrumentation_lock:
        if _registered:
            return None
        try:
            from phoenix.otel import register
        except ImportError as e:
            msg = (
                "PHOENIX_INSTRUMENT_LLM is set but phoenix.otel is not installed. "
                "Install: pip install arize-phoenix-otel openinference-instrumentation-openai"
            )
            logger.warning("%s (%s)", msg, e)
            return msg

        project = os.getenv("PHOENIX_PROJECT_NAME", "semantic_search")
        verbose = os.getenv("PHOENIX_VERBOSE", "").strip().lower() in ("1", "true", "yes")
        batch = os.getenv("PHOENIX_BATCH_EXPORT", "true").strip().lower() in (
            "1",
            "true",
            "yes",
            "",
        )
        try:
            register(
                project_name=project,
                auto_instrument=True,
                batch=batch,
                verbose=verbose,
            )
            _registered = True
            logger.info(
                "Phoenix OpenAI tracing enabled (project=%s). "
                "Ensure PHOENIX_COLLECTOR_ENDPOINT or OTLP endpoint matches your collector.",
                project,
            )
            return None
        except Exception as e:
            msg = f"Failed to register Phoenix tracing: {e}"
            logger.warning(msg)
            return msg
