"""findings-merge: contract checks, citation oracle, dedupe, and fix-ladder ordering.

Fails when a finding id or guideline_ids[0] does not match its report's
guideline, an id repeats, prose lacks a no_check_reason, or a finding has
neither fix.change nor prose.text.

Writes <audit_dir>/findings.json as {"findings": [finding...]}, each
finding shaped by schemas/finding.yaml.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from io_types import FindingsMergeInput, FindingsMergeOutput

# 12 = exclusive bound for G01-G11; must match references/guidelines.md and
# the report_gNN inputs in findings-merge/io.yaml.
GUIDELINE_IDS = [f"G{n:02d}" for n in range(1, 12)]

# Fix ladder: code/API changes first, prose-only last. Lower rank sorts first.
FIX_LADDER = {
    "code": 0, "api": 0, "comment-removal": 0,
    "lint": 1, "dependency-rule": 1, "test": 1, "verification": 1,
    "cli": 2, "structure": 2,
    "process": 3,
}
# Rank for a finding whose only remedy is AGENTS.md prose.
PROSE_RANK = 4

SEVERITY_RANK = {"high": 0, "medium": 1, "low": 2}

EVIDENCE_RE = re.compile(r"^(?P<path>[^:]+):(?P<start>\d+)(?:-(?P<end>\d+))?$")


class _LineCounts:
    def __init__(self, root: Path):
        self.root = root
        self.cache: dict[Path, int | None] = {}

    def resolves(self, ref: str) -> bool:
        m = EVIDENCE_RE.match(ref)
        if not m:
            return False
        target = (self.root / m["path"]).resolve()
        if not target.is_relative_to(self.root) or not target.is_file():
            return False
        if target not in self.cache:
            try:
                with target.open("rb") as fh:
                    self.cache[target] = sum(1 for _ in fh)
            except OSError:
                self.cache[target] = None
        count = self.cache[target]
        start = int(m["start"])
        end = int(m["end"] or start)
        return count is not None and 1 <= start <= end <= count


def _rank(finding: dict) -> tuple:
    prose_only = not finding["fix"]["change"].strip() and finding["prose"]["text"].strip()
    ladder = PROSE_RANK if prose_only else FIX_LADDER[finding["fix"]["kind"]]
    return (ladder, SEVERITY_RANK[finding["severity"]], finding["id"])


def _merge_into(base: dict, other: dict) -> None:
    for key in ("guideline_ids", "evidence"):
        base[key] += [v for v in other[key] if v not in base[key]]
    base["fix"]["cleanup"] += [v for v in other["fix"]["cleanup"] if v not in base["fix"]["cleanup"]]
    if SEVERITY_RANK[other["severity"]] < SEVERITY_RANK[base["severity"]]:
        base["severity"] = other["severity"]
    if not base["fix"]["enforced_by"]:
        base["fix"]["enforced_by"] = other["fix"]["enforced_by"]


def _dedupe(findings: list[dict]) -> list[dict]:
    merged: list[dict] = []
    for f in findings:
        for m in merged:
            if m["fix"]["kind"] == f["fix"]["kind"] and set(m["evidence"]) & set(f["evidence"]):
                _merge_into(m, f)
                break
        else:
            merged.append(f)
    return merged


def _contract_errors(gid: str, findings: list[dict], seen: set[str]) -> list[str]:
    """Auditor contract checks the schema cannot express; one line per failure."""
    errors = []
    for f in findings:
        fid = f["id"]
        if not fid.startswith(f"{gid}-"):
            errors.append(f"{gid}: finding id {fid} does not start with {gid}-")
        if f["guideline_ids"][0] != gid:
            errors.append(f"{gid}: finding {fid} guideline_ids[0] is {f['guideline_ids'][0]}, not {gid}")
        if fid in seen:
            errors.append(f"{gid}: finding id {fid} repeats")
        seen.add(fid)
        if f["prose"]["text"].strip() and not f["prose"]["no_check_reason"].strip():
            errors.append(f"{gid}: finding {fid} has prose.text but empty prose.no_check_reason")
        if not f["fix"]["change"].strip() and not f["prose"]["text"].strip():
            errors.append(f"{gid}: finding {fid} has neither fix.change nor prose.text")
    return errors


def findings_merge(inp: FindingsMergeInput) -> FindingsMergeOutput:
    root = Path(inp.workspace_abs).resolve()
    lines = _LineCounts(root)
    reports = [getattr(inp, f"report_{g.lower()}") for g in GUIDELINE_IDS]
    errors: list[str] = []
    seen: set[str] = set()
    for gid, report in zip(GUIDELINE_IDS, reports):
        errors += _contract_errors(gid, report["findings"], seen)
    if errors:
        raise ValueError("auditor findings break the finding contract:\n" + "\n".join(errors))
    kept, dropped, empty = [], [], []
    for gid, report in zip(GUIDELINE_IDS, reports):
        if not report["summary"].strip() and not report["findings"]:
            empty.append(gid)
        for f in report["findings"]:
            good = [e for e in f["evidence"] if lines.resolves(e)]
            dropped += [{"finding_id": f["id"], "evidence": e}
                        for e in f["evidence"] if e not in good]
            if good:
                kept.append({**f, "evidence": good, "fix": {**f["fix"], "cleanup": list(f["fix"]["cleanup"])},
                             "guideline_ids": list(f["guideline_ids"])})
    findings = sorted(_dedupe(kept), key=_rank)
    findings_path = Path(inp.audit_dir) / "findings.json"
    findings_path.write_text(json.dumps({"findings": findings}, indent=2) + "\n", encoding="utf-8")
    by_severity = {s: sum(1 for f in findings if f["severity"] == s) for s in SEVERITY_RANK}
    by_guideline = [
        {"guideline_id": gid, "adherence": report["adherence"],
         "count": sum(1 for f in findings if gid in f["guideline_ids"])}
        for gid, report in zip(GUIDELINE_IDS, reports)
    ]
    return FindingsMergeOutput(
        findings_path=str(findings_path),
        total=len(findings),
        by_severity=by_severity,
        by_guideline=by_guideline,
        dropped_citations=dropped,
        empty_auditors=empty,
    )
