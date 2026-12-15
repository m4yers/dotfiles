"""FLW-2-1 and FLW-6-3 through ``lint_skill``."""
from __future__ import annotations

from conftest import codes, findings_for

FRONT = "---\nname: demo\ntype: flow\ndescription: Demo flow.\n---\n\n# Demo\n"

PARAMS = "\n## Parameters\n\n- `name`: target.\n"
ALIASES = "\n## Aliases\n\n```bash\nD_X=~/x.sh\n```\n"
INVARIANTS = "\n## Invariants\n\n1. Commit after every edit.\n"
WORKFLOW = "\n## Workflow\n\n### Step 1: Go\n\nGoal: go.\n\n1. Do it.\n"
COMPLETION = (
    "\n## Completion\n\n| Status | Criteria |\n|---|---|\n"
    "| DONE | ok |\n| DONE_WITH_CONCERNS | ok |\n"
    "| BLOCKED | ok |\n| NEEDS_CONTEXT | ok |\n"
)


def skill(make_skill, *sections: str):
    return make_skill({"SKILL.md": FRONT + "".join(sections)})


# FLW-2-1 -------------------------------------------------------------------

def test_2_1_template_order_passes(make_skill):
    d = skill(make_skill, PARAMS, ALIASES, INVARIANTS, WORKFLOW, COMPLETION)
    assert "FLW-2-1" not in codes(d)


def test_2_1_invariants_after_workflow_fails(make_skill):
    d = skill(make_skill, PARAMS, ALIASES, WORKFLOW, INVARIANTS, COMPLETION)
    found = findings_for(d, "FLW-2-1")
    assert len(found) == 1
    assert "Invariants" in found[0].message


def test_2_1_aliases_before_parameters_fails(make_skill):
    d = skill(make_skill, ALIASES, PARAMS, INVARIANTS, WORKFLOW, COMPLETION)
    assert "FLW-2-1" in codes(d)


def test_2_1_completion_first_fails(make_skill):
    d = skill(make_skill, COMPLETION, INVARIANTS, WORKFLOW)
    assert "FLW-2-1" in codes(d)


def test_2_1_missing_sections_and_extra_h2_pass(make_skill):
    # Absent sections are other rules' business; other H2s go anywhere.
    d = skill(make_skill, "\n## Notes\n\nx\n", INVARIANTS,
              "\n## Examples\n\ny\n", WORKFLOW)
    assert "FLW-2-1" not in codes(d)


def test_2_1_headings_in_code_fence_ignored(make_skill):
    fenced = "\n```markdown\n## Parameters\n```\n"
    d = skill(make_skill, PARAMS, INVARIANTS, WORKFLOW, fenced, COMPLETION)
    assert "FLW-2-1" not in codes(d)


# FLW-6-3 -------------------------------------------------------------------

BASE = (PARAMS, ALIASES, INVARIANTS, WORKFLOW, COMPLETION)


def test_6_3_api_section_fails(make_skill):
    d = skill(make_skill, *BASE, "\n## API\n\nSee below.\n")
    assert "FLW-6-3" in codes(d)


def test_6_3_command_args_table_fails(make_skill):
    table = ("\n## Notes\n\n| Command | Args | Purpose |\n|---|---|---|\n"
             "| `add` | `<x>` | add x |\n")
    d = skill(make_skill, *BASE, table)
    assert "FLW-6-3" in codes(d)


def test_6_3_function_returns_table_fails(make_skill):
    table = ("\n## Notes\n\n| Function | Returns |\n| :-- | :-- |\n"
             "| `f()` | int |\n")
    d = skill(make_skill, *BASE, table)
    assert "FLW-6-3" in codes(d)


def test_6_3_completion_table_passes(make_skill):
    d = skill(make_skill, *BASE)
    assert "FLW-6-3" not in codes(d)


def test_6_3_command_without_arg_column_passes(make_skill):
    table = ("\n## Notes\n\n| Command | Purpose |\n|---|---|\n"
             "| `add` | add x |\n")
    d = skill(make_skill, *BASE, table)
    assert "FLW-6-3" not in codes(d)


def test_6_3_args_column_not_first_cell_command_passes(make_skill):
    table = ("\n## Notes\n\n| Name | Usage |\n|---|---|\n"
             "| x | y |\n")
    d = skill(make_skill, *BASE, table)
    assert "FLW-6-3" not in codes(d)


def test_6_3_table_in_code_fence_passes(make_skill):
    fenced = ("\n## Notes\n\n```markdown\n| Command | Args |\n|---|---|\n"
              "| add | x |\n```\n")
    d = skill(make_skill, *BASE, fenced)
    assert "FLW-6-3" not in codes(d)
