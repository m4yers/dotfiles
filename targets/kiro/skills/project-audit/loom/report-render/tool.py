"""report-render: render templates/report.md.j2 into <audit_dir>/report.md."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from io_types import ReportRenderInput, ReportRenderOutput

_SKILL = Path(__file__).resolve().parents[2]
_TEMPLATE = _SKILL / "templates" / "report.md.j2"
_RENDER = Path.home() / ".kiro" / "skills" / "home" / "template" / "scripts" / "render.sh"

# Fix-kind order the report groups findings by; mirrors findings-merge's ladder.
LADDER_KINDS = [
    "code", "api", "comment-removal", "lint", "dependency-rule", "test",
    "verification", "cli", "structure", "process",
]

# 60s: one template render; a hang means the renderer is broken.
RENDER_TIMEOUT_SECONDS = 60

# 30s: `git rev-parse HEAD` only.
GIT_TIMEOUT_SECONDS = 30

# 2000 chars: a Jinja error puts its message and failing line at the end
# of stderr; the tail keeps that and drops long tracebacks above it.
STDERR_TAIL_CHARS = 2000


def _head(workspace: str) -> str:
    proc = subprocess.run(["git", "-C", workspace, "rev-parse", "HEAD"],
                          capture_output=True, text=True, timeout=GIT_TIMEOUT_SECONDS)
    return proc.stdout.strip() if proc.returncode == 0 else ""


def report_render(inp: ReportRenderInput) -> ReportRenderOutput:
    findings = json.loads(Path(inp.findings_path).read_text(encoding="utf-8"))["findings"]
    surface = json.loads(Path(inp.surface_path).read_text(encoding="utf-8"))
    dismissed = set(inp.proposal["dismissed_finding_ids"])
    live = [f for f in findings if f["id"] not in dismissed]
    prose_only = [f for f in live if not f["fix"]["change"].strip() and f["prose"]["text"].strip()]
    groups = [
        {"kind": kind, "findings": [f for f in live if f["fix"]["kind"] == kind and f not in prose_only]}
        for kind in LADDER_KINDS
    ]
    counts = {k: len(surface[k]) for k in (
        "instruction_files", "lint_configs", "dep_rule_configs", "ci_files",
        "verification_tools", "cli_entrypoints", "feature_map_paths")}
    variables = {
        "workspace_abs": inp.workspace_abs,
        "head": _head(inp.workspace_abs),
        "languages": inp.languages,
        "build_system": inp.build_system,
        "test_system": inp.test_system,
        "surface_counts": counts,
        "comment_stats": inp.comment_stats,
        "by_guideline": inp.by_guideline,
        "groups": [g for g in groups if g["findings"]],
        "prose_only": prose_only,
        "dismissed": [f for f in findings if f["id"] in dismissed],
        "proposals": inp.proposal["proposals"],
        "patch_path": inp.patch_path,
        "issues": inp.issues,
        "dropped_citations": inp.dropped_citations,
        "empty_auditors": inp.empty_auditors,
    }
    audit_dir = Path(inp.audit_dir)
    vars_path = audit_dir / "report-vars.json"
    vars_path.write_text(json.dumps(variables, indent=2), encoding="utf-8")
    proc = subprocess.run(
        [str(_RENDER), "--template", str(_TEMPLATE), "--json-vars", str(vars_path),
         "--trim-blocks", "--lstrip-blocks"],
        capture_output=True, text=True, timeout=RENDER_TIMEOUT_SECONDS,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"report render failed (exit {proc.returncode}): {proc.stderr[-STDERR_TAIL_CHARS:]}")
    report_path = audit_dir / "report.md"
    report_path.write_text(proc.stdout, encoding="utf-8")
    return ReportRenderOutput(report_path=str(report_path), finding_count=len(live))
