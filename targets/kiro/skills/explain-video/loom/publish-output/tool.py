"""publish-output — deliver the final round's video and decide the run
status: BLOCKED when hard checks failed (nothing copied), DONE when the
review passed, DONE_WITH_CONCERNS when the loop ran out with notes open."""
from __future__ import annotations

import shutil
from pathlib import Path

from io_types import PublishOutputInput, PublishOutputOutput


def publish_output(inp: PublishOutputInput) -> PublishOutputOutput:
    check = inp.check
    open_notes = [f"{n['beat_id']}: {n['issue']}" for n in inp.notes] + list(check["findings"])
    if not check["hard_ok"]:
        return PublishOutputOutput(status="BLOCKED", video_path="",
                                   duration_s=check["duration_s"], open_notes=open_notes)
    out = Path(inp.out_path)
    # "xb" refuses to overwrite a video that appeared since ingest-input.
    with open(inp.video_path, "rb") as src, open(out, "xb") as dst:
        shutil.copyfileobj(src, dst)
    status = "DONE" if inp.verdict == "pass" else "DONE_WITH_CONCERNS"
    return PublishOutputOutput(status=status, video_path=str(out),
                               duration_s=check["duration_s"],
                               open_notes=[] if status == "DONE" else open_notes)
