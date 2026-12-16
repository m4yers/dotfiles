"""Check a storyboard for the rules its schema cannot express.

Usage: python3 storyboard_check.py <storyboard.json>
Exit 0 and print nothing when it passes; exit 1 and print one problem per
line otherwise. render.py imports problems() as a backstop, so a bad
storyboard fails before any slide or clip is written under a beat id.
Tests: test_storyboard_check.py.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

# 12 lines at 34 px with 1.45 line height fill the slide below the title.
MAX_CODE_LINES = 12
# Kokoro's inline pronunciation, [word](/phonemes/), for a word it cannot
# say; group 1 is the written word, group 2 the phonemes.
MARKUP_RE = re.compile(r"\[([^\]]+)\]\(/([^/)]+)/\)")
# File suffix -> MIME type for the data URI render.py embeds in the slide.
IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
               ".gif": "image/gif", ".svg": "image/svg+xml"}
# Firefox renders an SVG <img> only when its root element is in this namespace.
SVG_NS = "http://www.w3.org/2000/svg"


def svg_root_ok(path: Path) -> bool:
    try:
        return ET.parse(path).getroot().tag == f"{{{SVG_NS}}}svg"
    except ET.ParseError:
        return False


def dot_error(dot: str) -> str:
    """dot's error when it cannot draw 'dot' as SVG, else ''. dot exits 0 on a
    syntax error and prints no SVG, so the output is what tells."""
    run = subprocess.run(["dot", "-Tsvg"], input=dot, capture_output=True, text=True)
    if "<svg" in run.stdout:
        return ""
    return run.stderr.strip() or f"dot exited {run.returncode} with no SVG"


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
            elif kind == "diagram":
                dot = (visual.get("dot") or "").strip()
                error = dot_error(dot) if dot else ""
                if not dot:
                    out.append(f"{bid}: diagram beat has no dot source")
                elif error:
                    out.append(f"{bid}: dot cannot draw the diagram: {error}")
            elif kind == "image":
                src = Path((visual.get("image") or {}).get("source_path", ""))
                if not src.is_absolute() or not src.is_file():
                    out.append(f"{bid}: image source_path is not an absolute file: {src}")
                elif src.suffix.lower() not in IMAGE_TYPES:
                    out.append(f"{bid}: image {src.name} is not one of "
                               f"{', '.join(sorted(IMAGE_TYPES))}")
                elif src.suffix.lower() == ".svg" and not svg_root_ok(src):
                    out.append(f"{bid}: {src.name} is not well-formed SVG with "
                               f'xmlns="{SVG_NS}"; Firefox draws nothing for it')
            elif kind == "text" and not visual.get("bullets"):
                out.append(f"{bid}: text beat has no bullets")
    return out


if __name__ == "__main__":
    found = problems(json.loads(Path(sys.argv[1]).read_text()))
    print("\n".join(found))
    sys.exit(1 if found else 0)
