"""Check a storyboard for the rules its schema cannot express.

Usage: python3 storyboard_check.py <storyboard.json>
Exit 0 and print nothing when it passes; exit 1 and print one problem per
line otherwise. render.py imports problems() as a backstop, so a bad
storyboard fails before any slide or clip is written under a beat id.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

# 12 lines at 34 px with 1.45 line height fill the slide below the title.
MAX_CODE_LINES = 12


def problems(board: dict) -> list:
    out, seen = [], set()
    for scene in board.get("scenes", []):
        for beat in scene.get("beats", []):
            bid, visual = beat.get("id"), beat.get("visual", {})
            if bid in seen:
                out.append(f"beat id {bid!r} is used twice; ids name the slide and clip files")
            seen.add(bid)
            kind = visual.get("kind")
            if kind == "code":
                code = visual.get("code") or {}
                src = Path(code.get("source_path", ""))
                if not src.is_absolute() or not src.is_file():
                    out.append(f"{bid}: code source_path is not an absolute file: {src}")
                span = code.get("end_line", 0) - code.get("start_line", 1) + 1
                if span < 1 or span > MAX_CODE_LINES:
                    out.append(f"{bid}: code spans {span} lines; use 1-{MAX_CODE_LINES}")
            elif kind == "diagram" and not (visual.get("dot") or "").strip():
                out.append(f"{bid}: diagram beat has no dot source")
            elif kind == "text" and not visual.get("bullets"):
                out.append(f"{bid}: text beat has no bullets")
    return out


if __name__ == "__main__":
    found = problems(json.loads(Path(sys.argv[1]).read_text()))
    print("\n".join(found))
    sys.exit(1 if found else 0)
