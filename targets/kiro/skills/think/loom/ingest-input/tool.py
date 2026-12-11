"""Entry task: validate and normalise the caller-seeded question/context."""
from __future__ import annotations

from io_types import IngestInputInput, IngestInputOutput


def ingest_input(inp: IngestInputInput) -> IngestInputOutput:
    question = inp.question.strip()
    if not question:
        raise ValueError("question must not be empty")
    return IngestInputOutput(question=question, context=inp.context.strip())
