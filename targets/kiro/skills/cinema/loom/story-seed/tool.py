"""story-seed — revise-loop header: carries the run's subject, brief, and
sources plus the previous round's storyboard and notes into the loop, so
every loop-body task reads them from inside the region (loomv2 requires
the header to dominate the latch)."""
from __future__ import annotations

from io_types import StorySeedInput, StorySeedOutput


def story_seed(inp: StorySeedInput) -> StorySeedOutput:
    return StorySeedOutput.from_dict(inp.to_dict())
