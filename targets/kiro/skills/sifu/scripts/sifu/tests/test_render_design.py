"""design-render: the review card the design-review gate shows.

Driven through `python -m sifu task design-render <in> <out>`, the
entry loom's tool.sh calls; assertions read the written card.
"""
from __future__ import annotations

import subprocess
import sys

import yaml

WIDTH = 78

INTERFACE = {
    "frontmatter": {
        "name": "todo", "type": "interface",
        "description": 'Manages a markdown checkbox list. Use when the user '
                       'says "todo", "cross off".'},
    "sections": [{"heading": "todo", "outline": "x"},
                 {"heading": "Invocation", "outline": "x"},
                 {"heading": "API", "outline": "x"}],
    "files": [{"path": "scripts/todo.py",
               "purpose": "the seven commands, stdlib only",
               "content_outline": "long detail that must not show"}],
    "flow": [{"from": "caller", "to": "scripts/todo.py",
              "label": "$TODO <command> <path>"},
             {"from": "scripts/todo.py", "to": "<path>.md",
              "label": "atomic write"}],
    "cli_surface": [
        {"command": "next", "args": "<path>",
         "description": "print the current item; exit 1 if none"},
        {"command": "cross", "args": "<path> <comment>",
         "description": "close current as done"}],
    "behaviour": ["current item = first open '- [ ]'"],
    "decisions": [{"choice": "no markdown lib",
                   "because": "parsers rewrite files; line regexes "
                              "round-trip the format exactly, which a "
                              "library that renders HTML cannot do"}],
}


def task(tid, kind="tool", deps=(), **extra):
    return {"id": tid, "kind": kind, "label": f"{tid} role",
            "description": "d", "depends_on": list(deps), **extra}


WORKFLOW = {
    "frontmatter": {"name": "demo", "type": "workflow",
                    "description": 'Demo. Use when "demo".'},
    "sections": [],
    "files": [{"path": "loom/graph.yaml", "purpose": "the DAG",
               "content_outline": "x"}]
    + [{"path": f"loom/{t}/", "purpose": "p", "content_outline": "x"}
       for t in ("ingest-input", "draft-write", "draft-review",
                 "draft-accept", "check-a", "publish-output")],
    "tasks": [
        task("ingest-input"),
        task("draft-write", "agent", ["ingest-input"]),
        task("draft-review", "human", ["draft-write"]),
        task("draft-accept", deps=["draft-review"],
             latch={"header": "draft-write", "fuel": 3}),
        task("check-a-01", "agent", ["draft-accept"], ref="check-a"),
        task("check-a-02", "agent", ["draft-accept"], ref="check-a"),
        task("check-a-03", "agent", ["draft-accept"], ref="check-a"),
        task("lint-run", deps=["draft-accept"], when="x == 1"),
        task("publish-output", deps=["check-a-01", "check-a-02",
                                     "check-a-03", "lint-run"]),
    ],
    "decisions": [{"choice": "gate first", "because": "cheap to revise"}],
}


def render(tmp_path, design) -> list[str]:
    inp, out = tmp_path / "input.yaml", tmp_path / "output.yaml"
    inp.write_text(yaml.safe_dump({"design": design}), encoding="utf-8")
    subprocess.run([sys.executable, "-m", "sifu", "task", "design-render",
                    str(inp), str(out)], cwd=tmp_path, check=True)
    report = yaml.safe_load(out.read_text(encoding="utf-8"))["report_path"]
    assert report.endswith("design.txt")
    return open(report, encoding="utf-8").read().splitlines()


def after(lines, title):
    """Lines of one card section, up to the next blank line."""
    start = lines.index(title) + 1
    end = next((i for i in range(start, len(lines)) if not lines[i]),
               len(lines))
    return lines[start:end]


def test_interface_card_sections(tmp_path):
    lines = render(tmp_path, INTERFACE)
    assert lines[0].startswith("todo  ·  interface")
    assert "triggers: todo · cross off" in lines
    cmds = after(lines, "COMMANDS")
    assert [c.split()[0] for c in cmds] == ["next", "cross"]
    flow = after(lines, "HOW IT WORKS")
    assert flow[0].strip() == "caller"
    assert flow[-1].strip() == "▼ <path>.md"
    files = after(lines, "FILES")
    assert files[0].split() == ["SKILL.md", "Invocation", "·", "API"]
    assert "long detail" not in "\n".join(lines)


def test_every_line_fits_the_card(tmp_path):
    long_bullet = dict(INTERFACE, behaviour=["x" * 40 + " " + "y" * 35])
    for design in (INTERFACE, WORKFLOW, long_bullet):
        assert max(len(line) for line in render(tmp_path, design)) <= WIDTH


def test_commands_align_command_args_and_description(tmp_path):
    cmds = after(render(tmp_path, INTERFACE), "COMMANDS")
    assert cmds[0].index("<path>") == cmds[1].index("<path>")
    assert cmds[0].index("print") == cmds[1].index("close")


def test_long_decision_wraps_under_its_column(tmp_path):
    rows = after(render(tmp_path, INTERFACE), "DECISIONS")
    assert len(rows) > 1
    col = rows[0].index("parsers")
    assert all(r[:col].strip() == "" for r in rows[1:])


def test_workflow_stage_view(tmp_path):
    flow = after(render(tmp_path, WORKFLOW), "FLOW")
    order = [line.split()[2] if line[2] in "┌├└" else line.split()[1]
             for line in flow]
    assert order.index("ingest-input") < order.index("draft-write") \
        < order.index("draft-review") < order.index("draft-accept") \
        < order.index("publish-output")
    text = "\n".join(flow)
    header = next(line for line in flow if "draft-write" in line)
    latch = next(line for line in flow if "draft-accept" in line)
    assert "┐" in header and "↻ ≤3×" in header and "┘" in latch
    assert "check-a ×3" in text and "check-a-02" not in text
    assert "lint-run?" in text
    lint = next(line for line in flow if "lint-run" in line)
    shards = next(line for line in flow if "check-a ×3" in line)
    assert {shards.split()[0], lint.split()[0]} == {"┌", "└"}


def test_workflow_gates_and_task_folders(tmp_path):
    lines = render(tmp_path, WORKFLOW)
    assert "  you are asked 1×: draft-review" in lines
    files = after(lines, "FILES")
    assert any(f.split()[:2] == ["loom/<task>/", "6"] for f in files)


def test_optional_sections_absent_when_design_omits_them(tmp_path):
    bare = {k: v for k, v in INTERFACE.items()
            if k not in ("flow", "cli_surface", "behaviour")}
    lines = render(tmp_path, bare)
    for title in ("HOW IT WORKS", "COMMANDS", "BEHAVIOUR"):
        assert title not in lines
    assert "DECISIONS" in lines
