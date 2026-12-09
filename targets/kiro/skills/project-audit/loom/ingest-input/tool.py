"""ingest-input: canonicalise the workspace, create audit_dir, fingerprint."""
from __future__ import annotations

import sys
from pathlib import Path

from io_types import IngestInputInput, IngestInputOutput

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from workspace_fingerprint import fingerprint  # noqa: E402


def ingest_input(inp: IngestInputInput) -> IngestInputOutput:
    raw = Path(inp.workspace).expanduser()
    if not raw.is_dir():
        raise ValueError(
            f"NEEDS_CONTEXT: workspace {inp.workspace!r} is not a directory; "
            "pass --set workspace=<absolute repo path>")
    workspace = raw.resolve(strict=True)
    audit_dir = Path(inp.loom.workdir) / "audit"
    (audit_dir / "proposed").mkdir(parents=True, exist_ok=True)
    fp = fingerprint(workspace)
    return IngestInputOutput(
        workspace_abs=str(workspace),
        description=f"project-audit of {workspace.name or workspace}",
        audit_dir=str(audit_dir),
        workspace_fingerprint=fp["value"],
        is_git=fp["is_git"],
        build_system_override=inp.build_system_override,
        test_system_override=inp.test_system_override,
        cache_mode=inp.cache_mode,
    )
