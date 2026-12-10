"""ingest-input: canonicalise the workspace, create audit_dir, fingerprint,
and derive the findings-baseline cache key."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from io_types import IngestInputInput, IngestInputOutput

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from workspace_fingerprint import fingerprint  # noqa: E402

_CACHE_SH = Path.home() / ".kiro" / "skills" / "home" / "cache" / "scripts" / "cache.sh"

# Keyed by workspace only, not commit, so the next run on any commit finds it.
HISTORY_NAMESPACE = "project-audit-findings"

# 30s: `cache.sh key` hashes two strings; a hang means the cache is broken.
CACHE_TIMEOUT_SECONDS = 30


def _history_key(workspace: Path) -> str:
    fix = f"check `{_CACHE_SH} key --namespace {HISTORY_NAMESPACE} --part <path>` by hand, or rerun with cache_mode=bypass"
    try:
        proc = subprocess.run(
            [str(_CACHE_SH), "key", "--namespace", HISTORY_NAMESPACE, "--part", str(workspace)],
            capture_output=True, text=True, check=True, timeout=CACHE_TIMEOUT_SECONDS,
        )
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(f"cache key for the findings baseline failed (exit {exc.returncode}): "
                           f"{exc.stderr.strip()}; {fix}") from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"cache key for the findings baseline timed out after "
                           f"{CACHE_TIMEOUT_SECONDS}s; {fix}") from exc
    return f"{proc.stdout.strip()}/findings.json"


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
        history_key=_history_key(workspace),
    )
