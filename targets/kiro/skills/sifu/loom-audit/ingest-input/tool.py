"""ingest-input — audit subgraph entry: locate shape plus the design
(create) or change plan (update) to verify; pass-through."""
from __future__ import annotations

from io_types import IngestInputInput, IngestInputOutput


def ingest_input(inp: IngestInputInput) -> IngestInputOutput:
    # Review passes neither; emit explicit nulls (loomv2 io.md §6 rule 5).
    return IngestInputOutput.from_dict(
        {"design": None, "plan": None, **inp.to_dict()})
