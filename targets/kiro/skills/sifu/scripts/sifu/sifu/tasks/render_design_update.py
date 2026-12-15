"""Tool task: render the `design-author-update` change plan as a
review card for the `design-review-update` gate.

Same layout rules as create's card (`render_design.py`): 78-column
plain text that reads the same in vim, `less` or `cat`. The card shows
the change request, every file the plan touches grouped by directory
(`+` new, `~` changed, `-` removed) with its one-line summary, the open
questions, and why. Per-file `content_outline` stays in the YAML, where
modify-changes reads it.
"""
from __future__ import annotations

import textwrap
from pathlib import PurePosixPath

from sifu.tasks.render_design import WIDTH, _section, _two_columns
from sifu.utils import fail

_MARK = {"created": "+", "modified": "~", "deleted": "-"}
_LEGEND = "+ new  ~ changed  - removed"


def _render(payload: dict, canonical_yaml_path: str, skill: dict,
            change_request: str) -> str:
    """Return the update card. ``skill`` and ``change_request`` come
    from the graph (find-skill, gather-update)."""
    plan = payload.get("change_plan") or {}
    files = [f for f in plan.get("files") or [] if isinstance(f, dict)]
    for f in files:
        if f.get("action") not in _MARK:
            fail(f"unknown change-plan action '{f.get('action')}' for "
                 f"{f.get('path')}")
    out = _header(skill, files)
    out += textwrap.wrap(change_request.strip(), WIDTH)
    out += _section("CHANGES", _changes(files))
    out += _section("OPEN QUESTIONS", _numbered(plan.get("open_questions")))
    out += _section("WHY", _paragraphs(plan.get("rationale") or ""))
    out += ["", "─" * WIDTH,
            *textwrap.wrap(f"details: {canonical_yaml_path} (per-file "
                           "content outlines)", WIDTH), ""]
    return "\n".join(out)


def _header(skill: dict, files: list[dict]) -> list[str]:
    count = {a: sum(1 for f in files if f.get("action") == a)
             for a in _MARK}
    right = (f"{count['created']} new · {count['modified']} changed · "
             f"{count['deleted']} removed")
    left = f"{skill.get('name', '')}  ·  {skill.get('type', '')}  ·  update"
    return [left.ljust(WIDTH - len(right)) + right, "─" * WIDTH]


def _changes(files: list[dict]) -> list[str]:
    """One block per directory, in plan order; each row is the marked
    file name and its summary (plus `why:` when the file has one)."""
    groups: dict[str, list[dict]] = {}
    for f in files:
        path = PurePosixPath((f.get("path") or "").strip())
        groups.setdefault(str(path.parent), []).append(f)
    out = []
    for folder, group in groups.items():
        rows = []
        for f in group:
            text = " ".join((f.get("summary") or "").split())
            why = " ".join((f.get("rationale") or "").split())
            if why:
                text += f" — why: {why}"
            name = PurePosixPath(f.get("path", "")).name
            rows.append((f"{_MARK[f['action']]} {name}", text))
        out.append("  ./" if folder == "." else f"  {folder}/")
        out += _two_columns(rows, indent=4)
    return out + ["", f"  {_LEGEND}"] if out else []


def _numbered(items) -> list[str]:
    out = []
    for i, q in enumerate(items or [], start=1):
        out += textwrap.wrap(" ".join(str(q).split()), WIDTH,
                             initial_indent=f"  {i}. ",
                             subsequent_indent="     ")
    return out


def _paragraphs(text: str) -> list[str]:
    """Wrap prose at the card width, keeping `- ` bullets as bullets."""
    out = []
    for block in text.strip().split("\n\n"):
        for item in _items(block):
            bullet = item.startswith("- ")
            out += textwrap.wrap(item[2:] if bullet else item, WIDTH,
                                 initial_indent="  • " if bullet else "  ",
                                 subsequent_indent="    " if bullet
                                 else "  ")
    return out


def _items(block: str) -> list[str]:
    """Split a block into bullet items (``- `` lines and their
    continuations) or one joined paragraph."""
    items: list[str] = []
    for line in block.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("- ") or not items:
            items.append(line)
        else:
            items[-1] += " " + line
    return items
