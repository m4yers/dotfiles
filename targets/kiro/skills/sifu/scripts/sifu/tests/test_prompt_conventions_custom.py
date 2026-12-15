"""PMT rules and the prompt STY-1-4 / CMP exemptions through ``lint_skill``."""
from __future__ import annotations

from conftest import codes, findings_for

FRONT = (
    "---\nname: demo\ntype: prompt\n"
    'description: Explains a diff. Use when the user says "explain diff".\n'
    "---\n"
)
BODY = (
    "\n# Explain Diff\n\n"
    "Read the diff the operator names, or the staged changes when none is\n"
    "named, and explain what it changes and why at the logical level.\n"
)


def skill(make_skill, text: str, **extra: str):
    return make_skill({"SKILL.md": text, **extra})


def pmt(skill_dir) -> list[str]:
    return [c for c in codes(skill_dir) if c.startswith("PMT-")]


def test_valid_prompt_passes(make_skill):
    found = codes(skill(make_skill, FRONT + BODY))
    assert not [c for c in found if c.startswith("PMT-")]
    assert not {"STY-1-4", "CMP-1-1", "CMP-1-2"} & set(found)


def test_rfc_keywords_allowed(make_skill):
    text = FRONT + BODY + "\nYou MUST cite the file for every claim.\n"
    found = codes(skill(make_skill, text))
    assert not [c for c in found if c.startswith("PMT-")]
    assert "STY-1-4" not in found


# PMT-2-1 -------------------------------------------------------------------

def test_2_1_must_load_description_fails(make_skill):
    front = FRONT.replace(
        'Use when the user says "explain diff".',
        "MUST load whenever a diff is shown.")
    assert "PMT-2-1" in codes(skill(make_skill, front + BODY))


# PMT-3-1 -------------------------------------------------------------------

def test_3_1_missing_h1_fails(make_skill):
    d = skill(make_skill, FRONT + "\nExplain the diff.\n")
    assert "PMT-3-1" in codes(d)


def test_3_1_h1_without_prose_fails(make_skill):
    d = skill(make_skill, FRONT + "\n# Explain Diff\n")
    assert "PMT-3-1" in codes(d)


# PMT-3-2 -------------------------------------------------------------------

def test_3_2_over_max_lines_fails(make_skill):
    text = FRONT + BODY + "\nMore prose.\n" * 20
    assert "PMT-3-2" in codes(skill(make_skill, text))


# PMT-4-1 -------------------------------------------------------------------

def test_4_1_extra_section_fails(make_skill):
    text = FRONT + BODY + "\n## Parameters\n\nThe diff to explain.\n"
    found = findings_for(skill(make_skill, text), "PMT-4-1")
    assert len(found) == 1
    assert "Parameters" in found[0].message


# PMT-4-2 -------------------------------------------------------------------

def test_4_2_numbered_step_fails(make_skill):
    text = FRONT + BODY + "\n1. Read the diff.\n"
    assert "PMT-4-2" in codes(skill(make_skill, text))


# PMT-4-3 -------------------------------------------------------------------

def test_4_3_extra_file_fails(make_skill):
    d = skill(make_skill, FRONT + BODY, **{"references/x.md": "# X\n"})
    assert "PMT-4-3" in codes(d)


# PMT-4-4 -------------------------------------------------------------------

def test_4_4_completion_fails_once(make_skill):
    text = FRONT + BODY + "\n## Completion\n\nDone.\n"
    found = pmt(skill(make_skill, text))
    assert found == ["PMT-4-4"]
