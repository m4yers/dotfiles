"""proposal-check: deterministic oracle for proposal-draft, plus the patch.

Checks, one `issues[]` line per failure:
- every create/rewrite proposed_path sits under <audit_dir>/proposed and exists;
- every target_path stays inside the workspace; rewrite/delete targets exist,
  create targets do not;
- every existing rule line in surface.json is kept or dropped (by source),
  and no source appears more than once across kept and dropped;
- every kept/dropped source is a rule line in surface.json (or "" for new);
- every covered_by names a check in surface.json or a finding's enforced_by;
- every dismissed finding id exists in findings.json;
- every clusters[].finding_ids entry exists in findings.json and appears in
  at most one cluster;
- every codemod candidate has exactly one cleanup_mechanisms entry with a
  non-empty command, and every mechanism finding_id exists;
- every new kept rule (source "") names a finding_id whose
  prose.no_check_reason is non-empty;
- every create/rewrite proposed file contains each kept rule's text and
  each pointer command, and no dropped rule's text.
Writes <audit_dir>/agents-md.patch: unified diff per target, existing file
(or /dev/null for create) against the proposed file.
"""
from __future__ import annotations

import difflib
import json
import re
from collections import Counter
from pathlib import Path

from io_types import ProposalCheckInput, ProposalCheckOutput


# Leading list marker on a rule line (`- `, `* `, `1. `); surface.json rule
# text keeps it, a proposal's rule text may not.
LIST_MARKER_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")


def _rule_body(text: str) -> str:
    return LIST_MARKER_RE.sub("", text).strip()


def _content_issues(label: str, p: dict, text: str) -> list[str]:
    """Proposed file text against the proposal's declared rule accounting."""
    issues = []
    for rule in p["kept_rules"]:
        if _rule_body(rule["text"]) not in text:
            issues.append(f"{label}: kept rule text {rule['text']!r} is missing from the proposed file")
    for rule in p["dropped_rules"]:
        body = _rule_body(rule["text"])
        if body and body in text:
            issues.append(f"{label}: dropped rule text {rule['text']!r} ({rule['source']}) remains in the proposed file")
    for ptr in p["pointers"]:
        if ptr["command"].strip() not in text:
            issues.append(f"{label}: pointer command {ptr['command']!r} is absent from the proposed file")
    return issues


def _lines(path: Path) -> list[str]:
    if not path.is_file():
        return []
    return path.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True)


def _check_names(surface: dict, findings: list[dict]) -> set[str]:
    names = set()
    for key in ("lint_configs", "dep_rule_configs"):
        for entry in surface[key]:
            names |= {entry["path"], entry["tool"]}
    for entry in surface["ci_files"]:
        names |= {entry["path"], *entry["commands"]}
    for entry in surface["cli_entrypoints"]:
        names |= {entry["name"], entry["source"]}
    names |= {f["fix"]["enforced_by"] for f in findings}
    return {n.strip().lower() for n in names if n.strip()}


def _covered(covered_by: str, names: set[str]) -> bool:
    c = covered_by.strip().lower()
    return any(c == n or c in n or n in c for n in names)


def _inside(path: Path, root: Path) -> bool:
    return path.resolve().is_relative_to(root.resolve())


def proposal_check(inp: ProposalCheckInput) -> ProposalCheckOutput:
    workspace = Path(inp.workspace_abs)
    proposed_root = Path(inp.audit_dir) / "proposed"
    surface = json.loads(Path(inp.surface_path).read_text(encoding="utf-8"))
    findings = json.loads(Path(inp.findings_path).read_text(encoding="utf-8"))["findings"]
    rule_refs = {r["ref"] for f in surface["instruction_files"] for r in f["rules"]}
    no_check = {f["id"]: f["prose"]["no_check_reason"].strip() for f in findings}
    names = _check_names(surface, findings)
    issues: list[str] = []
    accounted: set[str] = set()
    source_counts: Counter[str] = Counter()
    patch: list[str] = []
    added = removed = changed = 0

    for p in inp.proposal["proposals"]:
        target = workspace / p["target_path"]
        proposed = Path(p["proposed_path"])
        label = p["target_path"]
        if Path(p["target_path"]).is_absolute() or not _inside(target, workspace):
            issues.append(f"{label}: target_path must be workspace-relative and inside the workspace")
            continue
        if p["action"] in ("create", "rewrite"):
            if not _inside(proposed, proposed_root):
                issues.append(f"{label}: proposed_path {proposed} is outside {proposed_root}")
                continue
            if not proposed.is_file():
                issues.append(f"{label}: proposed file {proposed} does not exist")
                continue
        if p["action"] == "create" and target.exists():
            issues.append(f"{label}: action create but the target already exists; use rewrite")
        if p["action"] in ("rewrite", "delete") and not target.is_file():
            issues.append(f"{label}: action {p['action']} but the target does not exist; use create")
        if p["action"] in ("create", "rewrite"):
            issues += _content_issues(label, p, proposed.read_text(encoding="utf-8", errors="replace"))
        for rule in p["kept_rules"]:
            if rule["source"]:
                accounted.add(rule["source"])
                source_counts[rule["source"]] += 1
                if rule["source"] not in rule_refs:
                    issues.append(f"{label}: kept rule source {rule['source']} is not a rule line in surface.json")
            elif not no_check.get(rule["finding_id"]):
                issues.append(
                    f"{label}: new kept rule {rule['text']!r} names finding_id {rule['finding_id']!r}, "
                    "which is not a finding with a non-empty prose.no_check_reason")
        for rule in p["dropped_rules"]:
            accounted.add(rule["source"])
            source_counts[rule["source"]] += 1
            if rule["source"] not in rule_refs:
                issues.append(f"{label}: dropped rule source {rule['source']} is not a rule line in surface.json")
            if not _covered(rule["covered_by"], names):
                issues.append(
                    f"{label}: covered_by {rule['covered_by']!r} ({rule['source']}) names no check in "
                    "surface.json and no finding enforced_by; keep the rule or name the enforcing check")
        old = _lines(target) if p["action"] != "create" else []
        new = _lines(proposed) if p["action"] != "delete" else []
        diff = list(difflib.unified_diff(
            old, new,
            fromfile="/dev/null" if p["action"] == "create" else f"a/{label}",
            tofile="/dev/null" if p["action"] == "delete" else f"b/{label}",
        ))
        if diff:
            changed += 1
            patch += [d if d.endswith("\n") else d + "\n" for d in diff]
            added += sum(1 for d in diff if d.startswith("+") and not d.startswith("+++"))
            removed += sum(1 for d in diff if d.startswith("-") and not d.startswith("---"))

    for ref, n in sorted(source_counts.items()):
        if n > 1:
            issues.append(f"{ref}: rule source appears {n} times across kept_rules and dropped_rules; keep exactly one")
    for ref in sorted(rule_refs - accounted):
        issues.append(f"{ref}: existing rule line is neither kept nor dropped")
    known_ids = {f["id"] for f in findings}
    for fid in inp.proposal["dismissed_finding_ids"]:
        if fid not in known_ids:
            issues.append(f"dismissed finding id {fid} is not in findings.json")
    cluster_counts: Counter[str] = Counter(
        fid for c in inp.proposal["clusters"] for fid in c["finding_ids"])
    for fid, n in sorted(cluster_counts.items()):
        if fid not in known_ids:
            issues.append(f"cluster finding id {fid} is not in findings.json")
        if n > 1:
            issues.append(f"finding {fid} appears in {n} clusters; put it in at most one")
    mechanisms: dict[str, list[dict]] = {}
    for m in inp.proposal["cleanup_mechanisms"]:
        mechanisms.setdefault(m["finding_id"], []).append(m)
        if m["finding_id"] not in known_ids:
            issues.append(f"cleanup mechanism finding id {m['finding_id']} is not in findings.json")
    for c in inp.codemod_candidates:
        fid = c["finding_id"]
        entries = mechanisms.get(fid, [])
        if len(entries) != 1:
            issues.append(f"codemod candidate {fid} ({c['cleanup_count']} cleanup sites) has "
                          f"{len(entries)} cleanup_mechanisms entries; give it exactly one")
        elif not entries[0]["command"].strip():
            issues.append(f"codemod candidate {fid}: cleanup mechanism command is empty")

    patch_path = Path(inp.audit_dir) / "agents-md.patch"
    patch_path.write_text("".join(patch), encoding="utf-8")
    return ProposalCheckOutput(
        patch_path=str(patch_path),
        files_changed=changed,
        lines_added=added,
        lines_removed=removed,
        issues=issues,
    )
