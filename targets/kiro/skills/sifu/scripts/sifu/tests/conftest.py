"""Shared fixtures: build a throwaway skill tree and lint it."""
from __future__ import annotations

from pathlib import Path

import pytest

from sifu.autochecks.checks import lint_skill


@pytest.fixture
def make_skill(tmp_path):
    """Write ``files`` ({relative path: text}) under a skill dir and
    return it. Parent directories are created as needed."""

    def _make(files: dict[str, str], name: str = "demo") -> Path:
        root = tmp_path / name
        for rel, text in files.items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return root

    return _make


def codes(skill_dir: Path) -> list[str]:
    """Rule codes ``lint_skill`` reports for ``skill_dir``, in order."""
    return [f.code for f in lint_skill(skill_dir)]


def findings_for(skill_dir: Path, code: str) -> list:
    """Findings ``lint_skill`` reports for one rule code."""
    return [f for f in lint_skill(skill_dir) if f.code == code]
