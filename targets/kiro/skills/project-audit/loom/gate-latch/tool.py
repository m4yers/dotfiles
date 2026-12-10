"""gate-latch: pass-through loop latch carrying the gate round out of the loop."""
from __future__ import annotations

from pathlib import Path

from io_types import GateLatchInput, GateLatchOutput


def gate_latch(inp: GateLatchInput) -> GateLatchOutput:
    return GateLatchOutput(
        verdict=inp.verdict,
        note=inp.note,
        report_path=inp.report_path,
        patch_path=inp.patch_path,
        proposed_dir=str(Path(inp.audit_dir) / "proposed"),
        finding_count=inp.finding_count,
        issues=list(inp.issues),
    )
