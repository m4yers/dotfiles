"""ingest-input — validate parameters, preflight host tools, pick the
output path. Fails with an actionable message instead of letting a later
render or encode step fail obscurely."""
from __future__ import annotations

import re
import shutil
from datetime import datetime
from pathlib import Path

from io_types import IngestInputInput, IngestInputOutput

OUT_DIR = Path.home() / ".kiro-cinema"
# 48 chars keeps file names readable in a Finder column.
SLUG_MAX = 48
# Host tools the scripts shell out to; uv also provides ffmpeg via pip.
REQUIRED_TOOLS = ("firefox", "dot", "uv")


def ingest_input(inp: IngestInputInput) -> IngestInputOutput:
    subject = inp.subject.strip()
    if not subject:
        raise ValueError("subject is empty: name what the video should explain")
    missing = [t for t in REQUIRED_TOOLS if shutil.which(t) is None]
    if missing:
        raise RuntimeError(f"missing host tools {missing}; firefox and graphviz "
                           "come from the OS image, uv from ~/.local/bin")
    sources = [Path(s).expanduser().resolve() for s in inp.sources or []]
    absent = [str(s) for s in sources if not s.exists()]
    if absent:
        raise FileNotFoundError(f"sources do not exist: {absent}")
    slug = re.sub(r"[^a-z0-9]+", "-", subject.lower()).strip("-")[:SLUG_MAX].strip("-")
    slug = slug or "film"
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    # A local-time prefix makes ~/.kiro-cinema sort by when a film was made.
    stem = f"{datetime.now():%Y%m%d-%H%M}-{slug}"
    out, n = OUT_DIR / f"{stem}.mp4", 2
    while out.exists():
        out, n = OUT_DIR / f"{stem}-{n}.mp4", n + 1
    return IngestInputOutput(subject=subject, brief=(inp.brief or "").strip(),
                             sources=[str(s) for s in sources], slug=slug,
                             out_path=str(out))
