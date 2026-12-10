"""findings-cluster-check: deterministic oracle for findings-cluster.

Checks, one `issues[]` line per failure:
- every dismissed finding id exists in findings.json;
- every clusters[].finding_ids entry exists in findings.json and appears in
  at most one cluster;
- every codemod candidate has exactly one cleanup_mechanisms entry with a
  non-empty command, and every mechanism finding_id exists.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from io_types import FindingsClusterCheckInput, FindingsClusterCheckOutput


def findings_cluster_check(inp: FindingsClusterCheckInput) -> FindingsClusterCheckOutput:
    findings = json.loads(Path(inp.findings_path).read_text(encoding="utf-8"))["findings"]
    known_ids = {f["id"] for f in findings}
    issues: list[str] = []
    for fid in inp.clustering["dismissed_finding_ids"]:
        if fid not in known_ids:
            issues.append(f"dismissed finding id {fid} is not in findings.json")
    cluster_counts: Counter[str] = Counter(
        fid for c in inp.clustering["clusters"] for fid in c["finding_ids"])
    for fid, n in sorted(cluster_counts.items()):
        if fid not in known_ids:
            issues.append(f"cluster finding id {fid} is not in findings.json")
        if n > 1:
            issues.append(f"finding {fid} appears in {n} clusters; put it in at most one")
    mechanisms: dict[str, list[dict]] = {}
    for m in inp.clustering["cleanup_mechanisms"]:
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
    return FindingsClusterCheckOutput(issues=issues)
