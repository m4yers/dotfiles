"""publish-output: suggest-only guard and final summary.

Recomputes the workspace fingerprint and fails when it differs from the
one ingest-input took, because the audit must not touch the workspace.
On an accepted verdict, saves findings.json to the cache at history_key as
the next run's baseline; the cache root sits outside the workspace, so the
fingerprint guard is unaffected. Computes the run `status` SKILL.md reports.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from io_types import PublishOutputInput, PublishOutputOutput

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from workspace_fingerprint import fingerprint, git_status_lines  # noqa: E402

_CACHE_SH = Path.home() / ".kiro" / "skills" / "home" / "cache" / "scripts" / "cache.sh"

# 30s: one cache write of a findings.json; a hang means the cache is broken.
CACHE_TIMEOUT_SECONDS = 30

# Modes under which `cache.sh set` writes; read-only and bypass are no-ops.
CACHE_WRITE_MODES = {"read-write", "write-only"}


def _rounds(workdir: Path) -> int:
    latch_dirs = [d for d in (workdir / "tasks").rglob("*-gate-latch") if d.is_dir()]
    return max((len(list(d.glob("iter-*"))) for d in latch_dirs), default=1)


def _status(inp: PublishOutputInput) -> str:
    if inp.verdict == "revise":
        return "BLOCKED"
    if inp.empty_auditors or inp.summaries_total == 0:
        return "DONE_WITH_CONCERNS"
    return "DONE"


def publish_output(inp: PublishOutputInput) -> PublishOutputOutput:
    current = fingerprint(inp.workspace_abs)
    if current["value"] != inp.workspace_fingerprint:
        status = "\n".join(git_status_lines(Path(inp.workspace_abs))) or "(file mtimes changed)"
        raise RuntimeError(f"workspace changed during audit: {inp.workspace_abs}\n{status}")
    saved = inp.verdict == "accept" and inp.cache_mode in CACHE_WRITE_MODES
    if inp.verdict == "accept":
        fix = ("report.md and agents-md.patch are already written; rerun with "
               "cache_mode=read-only or bypass to skip the baseline save")
        try:
            subprocess.run(
                [str(_CACHE_SH), "set", inp.history_key, "--mode", inp.cache_mode],
                input=Path(inp.findings_path).read_text(encoding="utf-8"),
                capture_output=True, text=True, check=True, timeout=CACHE_TIMEOUT_SECONDS,
            )
        except subprocess.CalledProcessError as exc:
            raise RuntimeError(f"cache set of findings baseline {inp.history_key} failed "
                               f"(exit {exc.returncode}): {exc.stderr.strip()}; {fix}") from exc
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError(f"cache set of findings baseline {inp.history_key} timed out after "
                               f"{CACHE_TIMEOUT_SECONDS}s; {fix}") from exc
    return PublishOutputOutput(
        report_path=inp.report_path,
        patch_path=inp.patch_path,
        proposed_dir=inp.proposed_dir,
        verdict=inp.verdict,
        finding_count=inp.finding_count,
        rounds=_rounds(Path(inp.loom.workdir)),
        gate_exhausted=inp.verdict == "revise",
        workspace_unchanged=True,
        baseline_saved=saved,
        status=_status(inp),
        issues=list(inp.issues),
    )
