"""publish-output: suggest-only guard and final summary.

Recomputes the workspace fingerprint and fails when it differs from the
one ingest-input took, because the audit must not touch the workspace.
"""
from __future__ import annotations

import sys
from pathlib import Path

from io_types import PublishOutputInput, PublishOutputOutput

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from workspace_fingerprint import fingerprint, git_status_lines  # noqa: E402


def _rounds(workdir: Path) -> int:
    latch_dirs = [d for d in (workdir / "tasks").rglob("*-gate-latch") if d.is_dir()]
    return max((len(list(d.glob("iter-*"))) for d in latch_dirs), default=1)


def publish_output(inp: PublishOutputInput) -> PublishOutputOutput:
    current = fingerprint(inp.workspace_abs)
    if current["value"] != inp.workspace_fingerprint:
        status = "\n".join(git_status_lines(Path(inp.workspace_abs))) or "(file mtimes changed)"
        raise RuntimeError(f"workspace changed during audit: {inp.workspace_abs}\n{status}")
    return PublishOutputOutput(
        report_path=inp.report_path,
        patch_path=inp.patch_path,
        proposed_dir=inp.proposed_dir,
        verdict=inp.verdict,
        finding_count=inp.finding_count,
        rounds=_rounds(Path(inp.loom.workdir)),
        gate_exhausted=inp.verdict == "revise",
        workspace_unchanged=True,
    )
