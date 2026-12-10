"""findings-merge: contract checks, citation oracle, dedupe, and block-then-scope ordering.

Fails when a finding id or guideline_ids[0] does not match its report's
guideline, an id repeats, a finding's metric is not one of its guideline's
metrics, a failed condition at the level above the score has no finding with
its metric, prose lacks a no_check_reason, a finding has
neither fix.change nor prose.text, or fix.change names no fix.enforced_by
check without a prose.no_check_reason. Also fails when a static finding has
no scope, an AGENTS.md finding's scope is not `project`, a GD finding not
about AGENTS.md sets a scope, a summary spans lines or runs past
SUMMARY_MAX_CHARS, or a detail runs past DETAIL_MAX_CHARS or cites a
path:line.

Sets each finding's block: `static` for GS guidelines and for AGENTS.md
findings from any guideline, `dynamic` otherwise. Orders static findings
outside-in by scope (project, package, file, function, block, line), then
dynamic findings; severity then id break ties.

Sets each finding's severity from the score-guidelines verdict: the lowest
adherence-scale level whose condition on the finding's metric fails (1 high,
2 medium, 3 low), low when none fails, high when the metric is "" because no
scale measures the problem. Adherence comes from the verdicts, not auditors.

Writes <audit_dir>/findings.json as {"findings": [finding...]}, each
finding shaped by schemas/finding.yaml.

Compares against the previous run's findings.json from the cache at
history_key: finding ids are per-run counters, so a finding matches across
runs on its primary guideline plus any shared evidence file path (line
numbers ignored). A cache miss yields `baseline: false` and empty new/fixed.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from io_types import FindingsMergeInput, FindingsMergeOutput

# GS01-GS08 static, GD01-GD05 dynamic; must match references/guidelines/ and
# the report_<id> inputs in findings-merge/io.yaml.
GUIDELINE_IDS = [f"GS{n:02d}" for n in range(1, 9)] + [f"GD{n:02d}" for n in range(1, 6)]

# 10: above ~10 cleanup sites a mechanical transform (codemod or script) is
# cheaper and safer than agent hand edits; findings-cluster must name one.
CODEMOD_CLEANUP_THRESHOLD = 10

_CACHE_SH = Path.home() / ".kiro" / "skills" / "home" / "cache" / "scripts" / "cache.sh"

# 30s: one cache read of a findings.json; a hang means the cache is broken.
CACHE_TIMEOUT_SECONDS = 30

# Static finding scopes, outside-in; earlier sorts first.
SCOPES = ["project", "package", "file", "function", "block", "line"]

BLOCK_ORDER = {"static": 0, "dynamic": 1}

# 120 chars: one report line for the summary.
SUMMARY_MAX_CHARS = 120

# 600 chars: two to four sentences of detail.
DETAIL_MAX_CHARS = 600

SEVERITY_RANK = {"high": 0, "medium": 1, "low": 2}

# Severity of a finding by the lowest scale level whose condition on its metric fails.
LEVEL_SEVERITY = {1: "high", 2: "medium", 3: "low"}

EVIDENCE_RE = re.compile(r"^(?P<path>[^:]+):(?P<start>\d+)(?:-(?P<end>\d+))?$")

PATH_LINE_RE = re.compile(r"[\w-]+(?:/[\w.-]+|\.[A-Za-z]\w*)+:\d+")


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


def _is_agents_md(f: dict) -> bool:
    if not f["fix"]["change"].strip() and f["prose"]["text"].strip():
        return True
    return any(ref.split(":")[0].endswith("AGENTS.md") for ref in f["evidence"] + f["fix"]["cleanup"])


def _block(gid: str, f: dict) -> str:
    return "static" if gid.startswith("GS") or _is_agents_md(f) else "dynamic"


def _rank(f: dict) -> tuple:
    scope = SCOPES.index(f["scope"]) if f["scope"] else 0
    return (BLOCK_ORDER[f["block"]], scope, SEVERITY_RANK[f["severity"]], f["id"])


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


def _baseline(history_key: str, cache_mode: str) -> list | None:
    fix = f"clear the baseline with `{_CACHE_SH} del {history_key}` or rerun with cache_mode=bypass"
    try:
        proc = subprocess.run(
            [str(_CACHE_SH), "get", history_key, "--mode", cache_mode],
            capture_output=True, text=True, check=True, timeout=CACHE_TIMEOUT_SECONDS,
        )
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(
            f"cache get of findings baseline {history_key} failed (exit {exc.returncode}): "
            f"{exc.stderr.strip()}; {fix}") from exc
    if not proc.stdout.strip():
        return None
    try:
        return json.loads(proc.stdout)["findings"]
    except (json.JSONDecodeError, KeyError, TypeError) as exc:
        raise RuntimeError(f"cached findings baseline {history_key} is corrupt ({exc!r}); {fix}") from exc


def _match_key(f: dict) -> tuple:
    return (f["guideline_ids"][0], frozenset(e.split(":")[0] for e in f["evidence"]))


def _matches(a: tuple, b: tuple) -> bool:
    return a[0] == b[0] and bool(a[1] & b[1])


def _trend(findings: list[dict], previous: list | None) -> dict:
    if previous is None:
        return {"baseline": False, "new": [], "fixed": [], "unchanged": []}
    prev_keys = [_match_key(f) for f in previous]
    cur_keys = [_match_key(f) for f in findings]
    new, unchanged = [], []
    for f, key in zip(findings, cur_keys):
        (unchanged if any(_matches(key, k) for k in prev_keys) else new).append(f["id"])
    fixed = [
        {"summary": f["summary"], "guideline_id": f["guideline_ids"][0], "evidence": f["evidence"]}
        for f, key in zip(previous, prev_keys)
        if not any(_matches(key, k) for k in cur_keys)
    ]
    return {"baseline": True, "new": new, "fixed": fixed, "unchanged": unchanged}


def _severity(finding: dict, verdict: dict) -> str:
    if not finding["metric"]:
        return "high"
    levels = [c["level"] for c in verdict["failed_conditions"] if c["metric"] == finding["metric"]]
    return LEVEL_SEVERITY[min(levels)] if levels else "low"


def _contract_errors(gid: str, findings: list[dict], seen: set[str], verdict: dict) -> list[str]:
    """Auditor contract checks the schema cannot express; one line per failure."""
    errors = []
    next_level = min(verdict["adherence"] + 1, 3)
    covered = {f["metric"] for f in findings}
    for c in verdict["failed_conditions"]:
        if verdict["adherence"] < 3 and c["level"] == next_level and c["metric"] not in covered:
            errors.append(f"{gid}: failed condition `{c['condition']}` (level {next_level}) has no "
                          f"finding with metric {c['metric']!r}; add one per failed condition")
    for f in findings:
        fid = f["id"]
        if f["metric"] and f["metric"] not in verdict["metrics"]:
            errors.append(f"{gid}: finding {fid} metric {f['metric']!r} is not a {gid} metric; "
                          f"use one of {sorted(verdict['metrics'])} or \"\"")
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
        if (f["fix"]["change"].strip() and not f["fix"]["enforced_by"].strip()
                and not f["prose"]["no_check_reason"].strip()):
            errors.append(f"{gid}: finding {fid} has fix.change but empty fix.enforced_by "
                          "and no prose.no_check_reason")
        agents_md = _is_agents_md(f)
        if _block(gid, f) == "static" and not f["scope"]:
            errors.append(f"{gid}: static finding {fid} has empty scope; set one of {SCOPES}")
        if agents_md and f["scope"] != "project":
            errors.append(f"{gid}: AGENTS.md finding {fid} has scope {f['scope']!r}; set scope project")
        if gid.startswith("GD") and not agents_md and f["scope"]:
            errors.append(f"{gid}: dynamic finding {fid} has scope {f['scope']!r}; set scope \"\"")
        if "\n" in f["summary"] or len(f["summary"]) > SUMMARY_MAX_CHARS:
            errors.append(f"{gid}: finding {fid} summary must be one line of at most "
                          f"{SUMMARY_MAX_CHARS} chars; move the rest to detail")
        if PATH_LINE_RE.search(f["summary"]):
            errors.append(f"{gid}: finding {fid} summary cites a path:line; move it to evidence")
        if len(f["detail"]) > DETAIL_MAX_CHARS:
            errors.append(f"{gid}: finding {fid} detail exceeds {DETAIL_MAX_CHARS} chars; "
                          "cut it to two to four sentences")
        if PATH_LINE_RE.search(f["detail"]):
            errors.append(f"{gid}: finding {fid} detail cites a path:line; move it to evidence")
    return errors


def findings_merge(inp: FindingsMergeInput) -> FindingsMergeOutput:
    root = Path(inp.workspace_abs).resolve()
    lines = _LineCounts(root)
    reports = [getattr(inp, f"report_{g.lower()}") for g in GUIDELINE_IDS]
    verdicts = {g: inp.verdicts[g.lower()] for g in GUIDELINE_IDS}
    errors: list[str] = []
    seen: set[str] = set()
    for gid, report in zip(GUIDELINE_IDS, reports):
        errors += _contract_errors(gid, report["findings"], seen, verdicts[gid])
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
                             "guideline_ids": list(f["guideline_ids"]),
                             "severity": _severity(f, verdicts[gid]),
                             "block": _block(gid, f)})
    findings = sorted(_dedupe(kept), key=_rank)
    findings_path = Path(inp.audit_dir) / "findings.json"
    findings_path.write_text(json.dumps({"findings": findings}, indent=2) + "\n", encoding="utf-8")
    by_severity = {s: sum(1 for f in findings if f["severity"] == s) for s in SEVERITY_RANK}
    by_guideline = [
        {"guideline_id": gid, "block": "static" if gid.startswith("GS") else "dynamic",
         "adherence": verdicts[gid]["adherence"],
         "count": sum(1 for f in findings if gid in f["guideline_ids"])}
        for gid in GUIDELINE_IDS
    ]
    return FindingsMergeOutput(
        findings_path=str(findings_path),
        total=len(findings),
        by_severity=by_severity,
        by_guideline=by_guideline,
        dropped_citations=dropped,
        empty_auditors=empty,
        trend=_trend(findings, _baseline(inp.history_key, inp.cache_mode)),
        codemod_candidates=[
            {"finding_id": f["id"], "cleanup_count": len(f["fix"]["cleanup"])}
            for f in findings if len(f["fix"]["cleanup"]) > CODEMOD_CLEANUP_THRESHOLD
        ],
    )
