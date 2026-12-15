"""audit-report: the fix report holds only findings in the plan's files."""
from __future__ import annotations

from pathlib import Path

from sifu.tasks import audit_report


def _finding(file_line: str, title: str) -> dict:
    return {"title": title, "file_line": file_line, "description": "d",
            "fix": "f", "check_id": "AUT-3-3", "confidence": 95}


def _inp(tmp_path: Path, plan) -> dict:
    return {
        "skill_dir": str(tmp_path / "skill"), "name": "demo",
        "category": "home", "type": "workflow",
        "autochecks": [_finding("SKILL.md:3", "in plan"),
                       _finding("loom/x/prompt.md.j2:9", "outside plan"),
                       _finding("references/gone.md:1", "deleted file")],
        "shards": [], "design": [], "design_update": [],
        "plan": plan, "__loom": {"workdir": str(tmp_path)},
    }


def test_plan_scopes_fix_report(tmp_path):
    plan = {"change_plan": {"files": [
        {"path": "SKILL.md", "action": "modified", "summary": "s"},
        {"path": "references/gone.md", "action": "deleted", "summary": "s"},
    ]}}
    out = audit_report.run(_inp(tmp_path, plan))
    assert out["errors"] == 3
    assert out["fix_errors"] == 1
    fix = Path(out["fix_report_path"]).read_text(encoding="utf-8")
    assert "in plan" in fix
    assert "outside plan" not in fix
    assert "deleted file" not in fix
    assert "outside plan" in Path(out["report_path"]).read_text(
        encoding="utf-8")


def test_also_at_site_in_plan_counts(tmp_path):
    inp = _inp(tmp_path, {"change_plan": {"files": [
        {"path": "loom/y/io.yaml", "action": "modified", "summary": "s"}]}})
    inp["autochecks"] = [{**_finding("loom/x/prompt.md.j2:9", "merged"),
                          "also_at": ["loom/y/io.yaml:4"]}]
    assert audit_report.run(inp)["fix_errors"] == 1


def test_no_plan_fix_report_is_full_report(tmp_path):
    out = audit_report.run(_inp(tmp_path, None))
    assert out["fix_report_path"] == out["report_path"]
    assert out["fix_errors"] == out["errors"] == 3
