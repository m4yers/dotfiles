"""publish-output — deliver the final round's video and decide the run
status: BLOCKED when hard checks failed (nothing copied), DONE when the
review passed, DONE_WITH_CONCERNS when the loop ran out with notes open.
Also reports the words the narration marked up because Kokoro could not
say them, so the operator can add them to PRONUNCIATIONS."""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

from io_types import PublishOutputInput, PublishOutputOutput

# MARKUP_RE lives in the cinema scripts package; add it to sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from storyboard_check import MARKUP_RE  # noqa: E402


def publish_output(inp: PublishOutputInput) -> PublishOutputOutput:
    check = inp.check
    open_notes = [f"{n['beat_id']}: {n['issue']}" for n in inp.notes] + list(check["findings"])
    said = {w: ps for s in inp.storyboard["scenes"] for b in s["beats"]
            for w, ps in MARKUP_RE.findall(b["narration"])}
    if not check["hard_ok"]:
        return PublishOutputOutput(status="BLOCKED", video_path="",
                                   duration_s=check["duration_s"], open_notes=open_notes,
                                   pronunciations=said)
    out = Path(inp.out_path)
    # "xb" refuses to overwrite a video that appeared since ingest-input.
    with open(inp.video_path, "rb") as src, open(out, "xb") as dst:
        shutil.copyfileobj(src, dst)
    status = "DONE" if inp.verdict == "pass" else "DONE_WITH_CONCERNS"
    return PublishOutputOutput(status=status, video_path=str(out),
                               duration_s=check["duration_s"],
                               open_notes=[] if status == "DONE" else open_notes,
                               pronunciations=said)
