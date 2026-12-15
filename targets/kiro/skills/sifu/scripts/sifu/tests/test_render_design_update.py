"""design-render-update: the review card the design-review-update gate
shows. Driven through `python -m sifu task design-render-update`."""
from __future__ import annotations

import subprocess
import sys

import yaml

WIDTH = 78


def change(path, action, summary, **extra):
    return {"path": path, "action": action, "summary": summary,
            "content_outline": "outline detail that must not show", **extra}


PLAN = {"change_plan": {
    "files": [
        change("references/new-rules.md", "created", "new rule file"),
        change("references/authoring.md", "modified",
               "type list gains the new type and the see-also list "
               "links the new rule file so the reader reaches it",
               rationale="keeps one type table"),
        change("SKILL.md", "modified", "intro lists the type"),
        change("scripts/old.py", "deleted", "replaced by new checks"),
    ],
    "open_questions": ["Keep the exemption?", "Different length cap?"],
    "rationale": "Wired like the last type.\n\n- one enum\n- one module",
}}


def render(tmp_path, plan=PLAN, check=True):
    inp, out = tmp_path / "input.yaml", tmp_path / "output.yaml"
    inp.write_text(yaml.safe_dump({
        "plan": plan, "name": "demo", "category": "home",
        "type": "workflow", "skill_dir": "/x/demo",
        "description": "add a new skill type"}), encoding="utf-8")
    proc = subprocess.run([sys.executable, "-m", "sifu", "task",
                           "design-render-update", str(inp), str(out)],
                          cwd=tmp_path, capture_output=True, text=True)
    if not check:
        return proc
    assert proc.returncode == 0, proc.stderr
    report = yaml.safe_load(out.read_text(encoding="utf-8"))["report_path"]
    assert report.endswith("design.txt")
    return open(report, encoding="utf-8").read().splitlines()


def section(lines, title):
    start = lines.index(title) + 1
    end = next((i for i in range(start, len(lines)) if not lines[i]),
               len(lines))
    return lines[start:end]


def test_header_counts_and_change_request(tmp_path):
    lines = render(tmp_path)
    assert lines[0].startswith("demo  ·  workflow  ·  update")
    assert lines[0].endswith("1 new · 2 changed · 1 removed")
    assert lines[2] == "add a new skill type"


def test_changes_grouped_by_directory_with_markers(tmp_path):
    rows = section(render(tmp_path), "CHANGES")
    assert rows[0] == "  references/"
    assert rows[1].split()[:2] == ["+", "new-rules.md"]
    assert rows[2].split()[:2] == ["~", "authoring.md"]
    assert "  ./" in rows and "  scripts/" in rows
    assert any(r.split()[:2] == ["-", "old.py"] for r in rows)
    assert "why: keeps one type table" in " ".join(" ".join(rows).split())


def test_summary_wraps_under_its_column(tmp_path):
    rows = section(render(tmp_path), "CHANGES")
    first = next(i for i, r in enumerate(rows) if "authoring.md" in r)
    col = rows[first].index("type list")
    assert rows[first + 1][:col].strip() == ""


def test_questions_numbered_and_rationale_bullets_kept(tmp_path):
    lines = render(tmp_path)
    assert section(lines, "OPEN QUESTIONS") == [
        "  1. Keep the exemption?", "  2. Different length cap?"]
    assert section(lines, "WHY") == [
        "  Wired like the last type.", "  • one enum", "  • one module"]


def test_card_fits_and_hides_outlines(tmp_path):
    lines = render(tmp_path)
    assert max(len(line) for line in lines) <= WIDTH
    assert "outline detail" not in "\n".join(lines)


def test_unknown_action_fails(tmp_path):
    bad = {"change_plan": {"files": [change("a.md", "renamed", "x")]}}
    proc = render(tmp_path, bad, check=False)
    assert proc.returncode != 0
    assert "unknown change-plan action 'renamed'" in proc.stderr + \
        proc.stdout
