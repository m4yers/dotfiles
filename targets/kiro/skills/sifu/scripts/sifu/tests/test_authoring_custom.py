"""Tests for authoring.md rules AUT-1-1, AUT-1-2, AUT-1-7, AUT-2-1,
AUT-3-1 and AUT-3-6, through ``lint_skill``."""
from __future__ import annotations

import pytest

from conftest import codes, findings_for
from sifu.autochecks import authoring
from sifu.tasks import find_skill

SKILL_MD = """---
name: demo
type: tool
description: Demo skill. Use when the user says "demo".
---

# Demo
"""


@pytest.fixture
def skills_root(tmp_path, monkeypatch):
    """Point SKILLS_ROOT at an empty ``tmp_path/skills``."""
    root = tmp_path / "skills"
    root.mkdir()
    monkeypatch.setattr(authoring, "SKILLS_ROOT", root)
    monkeypatch.setattr(find_skill, "SKILLS_ROOT", root)
    return root


# AUT-1-1 -------------------------------------------------------------------


def test_aut_1_1_outside_skills_root(make_skill, skills_root):
    skill = make_skill({"SKILL.md": SKILL_MD}, name="elsewhere/demo")
    assert "AUT-1-1" in codes(skill)


def test_aut_1_1_installed_path(make_skill, skills_root):
    skill = make_skill({"SKILL.md": SKILL_MD}, name="skills/home/demo")
    assert "AUT-1-1" not in codes(skill)


def test_aut_1_1_symlinked_source(make_skill, skills_root, tmp_path):
    skill = make_skill({"SKILL.md": SKILL_MD}, name="dotfiles/demo")
    (skills_root / "home").symlink_to(tmp_path / "dotfiles")
    assert "AUT-1-1" not in codes(skill.resolve())


# AUT-2-1 -------------------------------------------------------------------


@pytest.mark.parametrize("where", [
    "skills/home/demo", "skills/aws/dev/demo",
    "skills/aws/diagnostics/demo", "skills/aws/util/demo",
])
def test_aut_2_1_valid_category(make_skill, skills_root, where):
    skill = make_skill({"SKILL.md": SKILL_MD}, name=where)
    assert "AUT-2-1" not in codes(skill)


@pytest.mark.parametrize("where", [
    "skills/misc/demo", "skills/demo", "skills/aws/demo",
])
def test_aut_2_1_bad_category(make_skill, skills_root, where):
    skill = make_skill({"SKILL.md": SKILL_MD}, name=where)
    assert "AUT-2-1" in codes(skill)


def test_aut_2_1_symlinked_bad_category(make_skill, skills_root, tmp_path):
    skill = make_skill({"SKILL.md": SKILL_MD}, name="dotfiles/demo")
    (skills_root / "misc").symlink_to(tmp_path / "dotfiles")
    assert "AUT-2-1" in codes(skill.resolve())


def test_aut_2_1_skipped_when_not_installed(make_skill, skills_root):
    skill = make_skill({"SKILL.md": SKILL_MD}, name="elsewhere/demo")
    assert "AUT-2-1" not in codes(skill)


# AUT-1-2 -------------------------------------------------------------------


def test_aut_1_2_missing_skill_md(make_skill):
    skill = make_skill({"references/x.md": "# X\n"})
    assert codes(skill) == ["AUT-1-2"]


def test_aut_1_2_present(make_skill):
    skill = make_skill({"SKILL.md": SKILL_MD})
    assert "AUT-1-2" not in codes(skill)


# AUT-1-7 -------------------------------------------------------------------


@pytest.mark.parametrize("path", [
    "loom/task/io.yaml", "loom-audit/task/io.yaml",
    ".venv/lib/loom/task/x/io.yaml", "scripts/__pycache__/io.yaml",
    # Shapes, docs and fill-in templates, not the skill's own tasks.
    "schemas/io.yaml", "references/example/loom/task/io.yaml",
    "templates/task/io.yaml",
])
def test_aut_1_7_valid_or_skipped(make_skill, path):
    skill = make_skill({"SKILL.md": SKILL_MD, path: "inputs: {}\n"})
    assert "AUT-1-7" not in codes(skill)


@pytest.mark.parametrize("path", [
    "tasks/foo/io.yaml", "loom/io.yaml", "loom/group/task/io.yaml",
    "scripts/loom/task/io.yaml", "io.yaml", "loomx/task/io.yaml",
])
def test_aut_1_7_outside_loom_root(make_skill, path):
    skill = make_skill({"SKILL.md": SKILL_MD, path: "inputs: {}\n"})
    hits = findings_for(skill, "AUT-1-7")
    assert [f.filename for f in hits] == [path]


# AUT-3-1 -------------------------------------------------------------------


def test_aut_3_1_all_present(make_skill):
    skill = make_skill({"SKILL.md": SKILL_MD})
    assert "AUT-3-1" not in codes(skill)


@pytest.mark.parametrize("field", ["name", "type", "description"])
def test_aut_3_1_missing_field(make_skill, field):
    text = "\n".join(l for l in SKILL_MD.splitlines()
                     if not l.startswith(f"{field}:")) + "\n"
    skill = make_skill({"SKILL.md": text})
    hits = findings_for(skill, "AUT-3-1")
    assert len(hits) == 1 and field in hits[0].message
    # One code per condition: the format rules stay quiet.
    assert not {"AUT-3-2", "AUT-3-3", "AUT-3-4"} & set(codes(skill))


@pytest.mark.parametrize("value", ["", '""', "''"])
def test_aut_3_1_empty_field(make_skill, value):
    skill = make_skill({"SKILL.md": SKILL_MD.replace(
        "type: tool", f"type: {value}")})
    hits = findings_for(skill, "AUT-3-1")
    assert [(f.line, "type" in f.message) for f in hits] == [(3, True)]


def test_aut_3_1_no_frontmatter(make_skill):
    skill = make_skill({"SKILL.md": "# Demo\n"})
    assert len(findings_for(skill, "AUT-3-1")) == 3


# AUT-3-6 -------------------------------------------------------------------


def test_aut_3_6_folded_description(make_skill):
    text = SKILL_MD.replace(
        'description: Demo skill. Use when the user says "demo".',
        'description: >\n  Demo skill. Use when the user says "demo".')
    skill = make_skill({"SKILL.md": text})
    assert "AUT-3-6" in codes(skill)


def test_aut_3_6_single_line(make_skill):
    skill = make_skill({"SKILL.md": SKILL_MD})
    assert "AUT-3-6" not in codes(skill)
