"""Smoke test for report-render: renders templates/report.md.j2 through the
real template/scripts/render.sh with an empty audit, so a broken renderer
contract (flags, include dirs, template path) fails here instead of at the
end of a full audit run.

Run with the loomv2 venv (it carries pyyaml):
    ~/.kiro/skills/home/loomv2/scripts/loom/.venv/bin/python -m unittest test_tool
from this folder.
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
from io_types import ReportRenderInput  # noqa: E402
from tool import report_render  # noqa: E402
sys.path.pop(0)

_SURFACE_LISTS = (
    "instruction_files", "lint_configs", "dep_rule_configs", "ci_files",
    "verification_tools", "cli_entrypoints", "feature_map_paths", "skill_files",
    "self_verification_tools", "intent_doc_paths", "risk_zone_paths",
    "largest_files", "scan_warnings",
)


class ReportRenderSmokeTest(unittest.TestCase):
    def test_empty_audit_renders_report(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            audit = Path(tmp)
            findings = audit / "findings.json"
            findings.write_text(json.dumps({"findings": []}), encoding="utf-8")
            surface = {k: [] for k in _SURFACE_LISTS}
            surface["test_smells"] = {"no_assert_files": [], "snapshot_only_files": []}
            surface_path = audit / "surface.json"
            surface_path.write_text(json.dumps(surface), encoding="utf-8")
            inp = ReportRenderInput(
                workspace_abs=tmp,
                audit_dir=tmp,
                findings_path=str(findings),
                surface_path=str(surface_path),
                by_guideline=[],
                dropped_citations=[],
                empty_auditors=[],
                clustering={"dismissed_finding_ids": [], "clusters": [], "cleanup_mechanisms": []},
                issues=[],
                comment_stats={"code_lines": 0, "comment_lines": 0, "workaround_markers": 0},
                languages=[],
                build_system="unknown",
                test_system="unknown",
                trend={"baseline": False, "new": [], "fixed": [], "unchanged": []},
                top_dirs=[],
            )
            out = report_render(inp)
            report = Path(out.report_path)
            self.assertEqual(report, audit / "report.md")
            self.assertTrue(report.read_text(encoding="utf-8").strip())
            self.assertEqual(out.finding_count, 0)


if __name__ == "__main__":
    unittest.main()
