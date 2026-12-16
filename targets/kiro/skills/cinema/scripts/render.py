# /// script
# requires-python = ">=3.11,<3.12"
# dependencies = ["pygments", "pyyaml"]
# [tool.uv]
# no-build = true
# ///
# No lockfile, on purpose: `uv lock --script` resolves for every platform and
# locks manylinux_2_28 wheels (torch, numpy, onnxruntime) that cannot install
# on this glibc 2.26 host; unlocked `uv run --script` resolves for the host.
"""Render one 1920x1080 PNG per storyboard beat.

Usage: render.py <input.yaml> <output.yaml>   (cwd = task workdir)

input.yaml:  {storyboard: <schemas/storyboard.yaml>}
output.yaml: {frames: [{beat_id, png}]}  png is an absolute path
"""
import base64
import html
import shutil
import string
import struct
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import TextLexer, get_lexer_by_name, get_lexer_for_filename
from pygments.util import ClassNotFound

from storyboard_check import IMAGE_TYPES, problems

SKILL = Path(__file__).resolve().parent.parent
TEMPLATE = string.Template((SKILL / "templates" / "slide.html").read_text())
W, H = 1920, 1080
# 8 parallel Firefox instances: each start is ~3 s of mostly single-core
# work; beyond 8 the profile I/O contends and wall time stops dropping.
WORKERS = 8
# 90 s per screenshot: a cold Firefox start measured 3 s; the margin covers
# a loaded host without letting a hung instance stall the run.
SHOT_TIMEOUT_S = 90
# Graphviz defaults for the dark slide theme; a beat's dot source still
# overrides any of these for its focus nodes and edges.
DOT_DEFAULTS = [
    "-Gbgcolor=transparent", "-Gfontcolor=#e6e6e6", "-Gfontname=DejaVu Sans",
    "-Nfontcolor=#e6e6e6", "-Ncolor=#9aa0a6", "-Nfontname=DejaVu Sans",
    "-Ecolor=#9aa0a6", "-Efontcolor=#e6e6e6", "-Efontname=DejaVu Sans",
]
STYLE = "monokai"


def text_body(visual: dict) -> str:
    items = "".join(f"<li>{html.escape(b)}</li>" for b in visual.get("bullets") or [])
    return f"<ul>{items}</ul>" if items else ""


def code_body(visual: dict) -> str:
    code = visual.get("code") or {}
    src = Path(code.get("source_path", ""))
    if not src.is_absolute() or not src.is_file():
        sys.exit(f"render: code beat source_path is not an absolute file: {src}")
    lines = src.read_text(errors="replace").splitlines()
    start, end = code["start_line"], min(code["end_line"], len(lines))
    if start > end:
        sys.exit(f"render: {src} has no lines {start}-{code['end_line']}")
    try:
        lexer = (get_lexer_by_name(code["language"]) if code.get("language")
                 else get_lexer_for_filename(src.name))
    except ClassNotFound:
        lexer = TextLexer()
    # nowrap output closes every span at each newline, so it splits per line.
    rendered = highlight("\n".join(lines[start - 1:end]), lexer,
                         HtmlFormatter(nowrap=True, style=STYLE)).rstrip("\n").split("\n")
    marked = set(code.get("highlight") or [])
    rows = []
    for n, row in enumerate(rendered, start):
        cls = "hl" if n in marked else ("dim" if marked else "")
        rows.append(f'<span class="line {cls}"><span class="ln">{n}</span>{row}</span>')
    return f'<div class="code"><pre>{"".join(rows)}</pre></div>'


def diagram_body(visual: dict) -> str:
    dot = visual.get("dot") or ""
    run = subprocess.run(["dot", "-Tsvg", *DOT_DEFAULTS], input=dot,
                         capture_output=True, text=True)
    if run.returncode != 0:
        sys.exit(f"render: dot failed: {run.stderr.strip()}")
    svg = run.stdout[run.stdout.index("<svg"):]
    # Drop the fixed pt size so CSS scales the diagram to the slide box, and
    # pin the scaled drawing to the top of that box, under the title.
    head, rest = svg.split(">", 1)
    head = " ".join(p for p in head.split(" ") if not p.startswith(("width=", "height=")))
    head += ' preserveAspectRatio="xMidYMin meet"'
    return f'<div class="diagram">{head}>{rest}</div>'


def image_body(visual: dict) -> str:
    # A data URI keeps the slide self-contained, and an SVG loaded through
    # <img> cannot run scripts or fetch anything.
    src = Path(visual["image"]["source_path"])
    data = base64.b64encode(src.read_bytes()).decode()
    return (f'<div class="diagram"><img alt="" '
            f'src="data:{IMAGE_TYPES[src.suffix.lower()]};base64,{data}"></div>')


BODIES = {"text": text_body, "code": code_body, "diagram": diagram_body,
          "image": image_body}


def png_size(path: Path) -> tuple[int, int]:
    with path.open("rb") as fh:
        head = fh.read(24)
    return struct.unpack(">II", head[16:24]) if head[:8] == b"\x89PNG\r\n\x1a\n" else (0, 0)


def shoot(page: Path, png: Path) -> None:
    profile = Path(tempfile.mkdtemp(prefix="ff-", dir=page.parent))
    try:
        # --screenshot needs an absolute output path: a relative one exits 0
        # and writes nothing.
        subprocess.run(["firefox", "--headless", "--no-remote", "-profile", str(profile),
                        f"--window-size={W},{H}", "--screenshot", str(png),
                        page.as_uri()],
                       capture_output=True, text=True, timeout=SHOT_TIMEOUT_S, check=True)
    except subprocess.TimeoutExpired:
        sys.exit(f"render: firefox timed out after {SHOT_TIMEOUT_S}s on {page}")
    except subprocess.CalledProcessError as e:
        sys.exit(f"render: firefox exited {e.returncode} on {page}: {(e.stderr or '')[-500:]}")
    finally:
        shutil.rmtree(profile, ignore_errors=True)
    if not png.is_file() or png_size(png) != (W, H):
        sys.exit(f"render: screenshot missing or not {W}x{H}: {png}")


def main(inp_path: str, out_path: str) -> None:
    board = yaml.safe_load(Path(inp_path).read_text())["storyboard"]
    found = problems(board)
    if found:
        sys.exit("render: storyboard problems:\n" + "\n".join(found))
    work = Path.cwd().resolve()
    pages, frames = work / "slides", work / "frames"
    pages.mkdir(exist_ok=True)
    frames.mkdir(exist_ok=True)
    css = HtmlFormatter(style=STYLE).get_style_defs(".code")
    jobs = []
    for scene in board["scenes"]:
        for beat in scene["beats"]:
            visual = beat["visual"]
            body = BODIES[visual["kind"]](visual)
            page = pages / f"{beat['id']}.html"
            page.write_text(TEMPLATE.substitute(
                title=html.escape(visual["title"]), body=body, pygments_css=css))
            jobs.append((beat["id"], page, frames / f"{beat['id']}.png"))
    with ThreadPoolExecutor(WORKERS) as pool:
        list(pool.map(lambda j: shoot(j[1], j[2]), jobs))
    out = {"frames": [{"beat_id": b, "png": str(p)} for b, _, p in jobs]}
    Path(out_path).write_text(yaml.safe_dump(out, sort_keys=False))


if __name__ == "__main__":
    main(*sys.argv[1:3])
