"""report-render: render templates/report.md.j2 into <audit_dir>/report.md.

Also computes the trust-ladder verdict from by_guideline adherence and the
surface.json risk_zone_paths; TRUST_LEVELS mirrors references/guidelines.md.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import yaml

from io_types import ReportRenderInput, ReportRenderOutput

_SKILL = Path(__file__).resolve().parents[2]
_TEMPLATE = _SKILL / "templates" / "report.md.j2"
_RENDER = Path.home() / ".kiro" / "skills" / "home" / "template" / "scripts" / "render.sh"
_SECURE_LLM_TEMPLATES = Path.home() / ".kiro" / "skills" / "home" / "secure-llm" / "templates"

# Fix-kind order the report groups findings by; mirrors findings-merge's ladder.
LADDER_KINDS = [
    "code", "api", "comment-removal", "lint", "dependency-rule", "test",
    "verification", "cli", "structure", "process",
]

# A kind missing here would drop its findings from every report group.
_FIX_KINDS = set(yaml.safe_load((_SKILL / "schemas" / "finding.yaml").read_text(encoding="utf-8"))
                 ["properties"]["fix"]["properties"]["kind"]["enum"])
if set(LADDER_KINDS) != _FIX_KINDS:
    raise RuntimeError(
        f"LADDER_KINDS {sorted(LADDER_KINDS)} != schemas/finding.yaml fix.kind enum {sorted(_FIX_KINDS)}")

# Trust ladder: (level, name, cumulative minimum adherence per guideline).
# Mirrors the Trust ladder section of references/guidelines.md.
TRUST_LEVELS = [
    (1, "read-only", {}),
    (2, "act on tasks", {"G07": 2, "G11": 2, "G12": 2}),
    (3, "own an outcome", {"G07": 2, "G11": 2, "G12": 2, "G01": 2, "G09": 2, "G10": 2}),
    (4, "merge own PRs", {"G07": 2, "G11": 3, "G12": 3, "G01": 2, "G09": 2, "G10": 2, "G13": 2}),
]

# Level whose agents may merge their own PRs, outside risk zones only.
MERGE_LEVEL = 4

# G13 adherence below which risk zones are not listed, so no area is merge-safe.
RISK_ZONES_LISTED = 2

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


def _trust(by_guideline: list, risk_zones: list[dict], top_dirs: list) -> dict:
    adherence = {g["guideline_id"]: g["adherence"] for g in by_guideline}
    level, name = next((lv, nm) for lv, nm, minima in reversed(TRUST_LEVELS)
                       if all(adherence.get(g, 0) >= m for g, m in minima.items()))
    human = [z["path"] for z in risk_zones]
    if adherence.get("G13", 0) < RISK_ZONES_LISTED:
        merge_ok: list[str] = []
        verdict = "Risk zones must be listed and gated (G13) before agents merge anywhere."
    elif level < MERGE_LEVEL:
        merge_ok = []
        verdict = f"Trust level {name!r} does not allow merging; keep a human on every PR."
    else:
        merge_ok = [d["path"] for d in top_dirs
                    if not any(d["path"] == z or d["path"].startswith(f"{z}/") for z in human)]
        verdict = (f"Agents may merge in {', '.join(merge_ok) or '(none)'}; "
                   f"keep a human on {', '.join(human) or '(none)'}.")
    return {"level": level, "name": name, "merge_ok": merge_ok,
            "human_required": human, "verdict": verdict}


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
        "verification_tools", "cli_entrypoints", "feature_map_paths", "skill_files",
        "self_verification_tools", "intent_doc_paths", "risk_zone_paths")}
    counts["no_assert_files"] = len(surface["test_smells"]["no_assert_files"])
    counts["snapshot_only_files"] = len(surface["test_smells"]["snapshot_only_files"])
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
        "clusters": inp.proposal["clusters"],
        "mechanisms": {m["finding_id"]: m for m in inp.proposal["cleanup_mechanisms"]},
        "trend": inp.trend,
        "skill_files": surface["skill_files"],
        "risk_zone_paths": surface["risk_zone_paths"],
        "largest_files": surface["largest_files"],
        "scan_warnings": surface["scan_warnings"],
        "trust": _trust(inp.by_guideline, surface["risk_zone_paths"], inp.top_dirs),
    }
    audit_dir = Path(inp.audit_dir)
    vars_path = audit_dir / "report-vars.json"
    vars_path.write_text(json.dumps(variables, indent=2), encoding="utf-8")
    proc = subprocess.run(
        [str(_RENDER), "--template", str(_TEMPLATE), "--json-vars", str(vars_path),
         "--include-dir", str(_SECURE_LLM_TEMPLATES),
         "--trim-blocks", "--lstrip-blocks"],
        capture_output=True, text=True, timeout=RENDER_TIMEOUT_SECONDS,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"report render failed (exit {proc.returncode}): {proc.stderr[-STDERR_TAIL_CHARS:]}")
    report_path = audit_dir / "report.md"
    report_path.write_text(proc.stdout, encoding="utf-8")
    return ReportRenderOutput(report_path=str(report_path), finding_count=len(live))
