#!/usr/bin/env python3
"""Workspace fingerprint for the project-audit suggest-only guard.

fingerprint(path) -> {"is_git": bool, "value": "<sha256 hex>"}

- git work tree: sha256 over `git rev-parse HEAD` plus
  `git status --porcelain=v1 -uall`.
- otherwise: sha256 over the sorted `<relative path>\\0<mtime_ns>` listing.

CLI: python3 workspace_fingerprint.py <path>   (prints the JSON object)
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

# 120s: `git status -uall` on a large monorepo can take tens of seconds;
# this bounds a hung git without failing normal repos.
GIT_TIMEOUT_SECONDS = 120

# VCS, virtualenv, and vendored dependency trees: they churn without user
# edits. Shared by every non-git walk (fingerprint and scan-agent-surface).
SKIP_DIRS = {".git", ".venv", "node_modules", "vendor"}


def _git(path: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(path), *args],
        capture_output=True, text=True, errors="replace",
        timeout=GIT_TIMEOUT_SECONDS,
    )


def git_status_lines(path: Path) -> list[str]:
    """Return `git status --porcelain=v1 -uall` lines, [] on failure.

    Diagnostic use only (publish-output's error message); fingerprint()
    fails instead of falling back.
    """
    proc = _git(path, "status", "--porcelain=v1", "-uall")
    return proc.stdout.splitlines() if proc.returncode == 0 else []


def walk_files(path: Path) -> Iterator[Path]:
    """Yield every file under `path`, skipping SKIP_DIRS, in sorted dir order."""
    for root, dirs, files in os.walk(path):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in files:
            yield Path(root) / name


def _walk_listing(path: Path) -> list[str]:
    rows = []
    for p in walk_files(path):
        try:
            mtime = p.stat().st_mtime_ns
        except OSError:
            continue
        rows.append(f"{p.relative_to(path)}\0{mtime}")
    return sorted(rows)


def fingerprint(path: str | Path) -> dict:
    root = Path(path).resolve(strict=True)
    head = _git(root, "rev-parse", "HEAD")
    h = hashlib.sha256()
    if head.returncode == 0:
        h.update(head.stdout.strip().encode())
        h.update(b"\0")
        status = _git(root, "status", "--porcelain=v1", "-uall")
        if status.returncode != 0:
            raise RuntimeError(f"git status failed in {root}: {status.stderr.strip()}")
        h.update("\n".join(status.stdout.splitlines()).encode())
        return {"is_git": True, "value": h.hexdigest()}
    h.update("\n".join(_walk_listing(root)).encode())
    return {"is_git": False, "value": h.hexdigest()}


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: workspace_fingerprint.py <path>", file=sys.stderr)
        return 2
    print(json.dumps(fingerprint(argv[1])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
