"""Tests for the workflow-conventions autochecks added for WFL-2-3,
3-6, 4-2, 4-3, 6-1, 6-2, 7-1, plus the loom-validate and WFL-3-1
coverage behind the WFL-6-1, WFL-6-2 and WFL-10-4 back-pointers."""
from __future__ import annotations

import stat

import yaml

from conftest import codes, findings_for

FULL_BODY = """\
# Demo

Demo skill.

## Parameters

- `name`

## Rules

1. Rule.

## Workflow

### Step 1: Ingest

1. Go.

## Helper: Dispatch agent task

Dispatch.

## Helper: Drive human gate

Drive.

## Completion

| Status | Criteria |
|---|---|
| DONE | done |
"""


def skill_md(body: str = FULL_BODY, name: str = "demo") -> str:
    return (f"---\nname: {name}\ntype: workflow\n"
            f"description: Demo. Use when testing.\n---\n\n{body}")


def io_yaml(inp: dict, out: dict, meta: bool = False) -> str:
    props = dict(inp)
    if meta:
        props.update({"__loom": {}, "__task": {}})
    return yaml.safe_dump({
        "version": 1,
        "input": {"type": "object", "additionalProperties": False,
                  "properties": props, "required": sorted(props)},
        "output": {"type": "object", "additionalProperties": False,
                   "properties": out, "required": sorted(out)},
    }, sort_keys=False)


TOOL_SH = "#!/bin/sh\ncat\n"
S = {"type": "string"}


def task(tid, kind="tool", deps=(), inp=None, **extra):
    entry = {"id": tid, "kind": kind, "version": 1}
    if deps:
        entry["depends_on_all"] = list(deps)
    if inp:
        entry["input"] = inp
    entry.update(extra)
    return entry


def graph(tasks, latches=None) -> str:
    data = {"tasks": tasks}
    if latches:
        data["latches"] = latches
    return yaml.safe_dump(data, sort_keys=False)


def tool_folder(tid, inp, out) -> dict:
    return {f"loom/{tid}/io.yaml": io_yaml(inp, out),
            f"loom/{tid}/tool.sh": TOOL_SH}


LINEAR_GRAPH = graph([
    task("ingest-input"),
    task("demo-ask", "agent", ["ingest-input"],
         {"name": "${task:ingest-input:name}"}),
    task("publish-output", deps=["demo-ask"],
         inp={"answer": "${task:demo-ask:answer}"}),
])

GOOD_PROMPT = """\
# Ask {{ input.name }}

## Output

```bash
LOOM={{ input.__loom.runtime }}
WD={{ input.__loom.workdir }}
$LOOM output init "$WD" --task '{{ input.__task.id }}'
$LOOM output add "$WD" --task '{{ input.__task.id }}' --set answer=x
```
"""


def linear_files(prompt: str = GOOD_PROMPT, body_name="prompt.md.j2",
                 ask_kind="agent", **overrides) -> dict:
    g = LINEAR_GRAPH if ask_kind == "agent" else \
        LINEAR_GRAPH.replace("kind: agent", f"kind: {ask_kind}")
    files = {
        "SKILL.md": skill_md(),
        "loom/graph.yaml": g,
        **tool_folder("ingest-input", {"name": S}, {"name": S}),
        "loom/demo-ask/io.yaml": io_yaml({"name": S}, {"answer": S},
                                         meta=True),
        f"loom/demo-ask/{body_name}": prompt,
        **tool_folder("publish-output", {"answer": S}, {"answer": S}),
    }
    files.update(overrides)
    return files


def build(make_skill, files):
    root = make_skill(files)
    for sh in root.glob("loom*/*/tool.sh"):
        sh.chmod(sh.stat().st_mode | stat.S_IXUSR)
    return root


# ---------------------------------------------------------------- baseline


def test_linear_fixture_is_clean(make_skill):
    root = build(make_skill, linear_files())
    mine = {"WFL-2-3", "WFL-3-1", "WFL-3-4", "WFL-3-6", "WFL-4-1",
            "WFL-4-2", "WFL-4-3", "WFL-6-1", "WFL-6-2", "WFL-7-1"}
    assert [c for c in codes(root) if c in mine] == []


# ---------------------------------------------------------------- WFL-2-3


def test_2_3_missing_required_section(make_skill):
    body = FULL_BODY.replace("## Rules\n\n1. Rule.\n\n", "")
    root = make_skill({"SKILL.md": skill_md(body)})
    msgs = [f.message for f in findings_for(root, "WFL-2-3")]
    assert any("'## Rules'" in m for m in msgs)


def test_2_3_missing_helper_flagged_when_graph_has_its_kind(make_skill):
    body = FULL_BODY.replace("## Helper: Drive human gate\n\nDrive.\n\n", "")
    files = linear_files(body_name="message.md.j2", ask_kind="human")
    files["SKILL.md"] = skill_md(body)
    root = build(make_skill, files)
    msgs = [f.message for f in findings_for(root, "WFL-2-3")]
    assert any("Helper: Drive human gate" in m for m in msgs)


def test_2_3_helper_not_required_without_its_kind(make_skill):
    body = FULL_BODY.replace("## Helper: Drive human gate\n\nDrive.\n\n", "")
    files = linear_files()  # agent and tool tasks only, no human task
    files["SKILL.md"] = skill_md(body)
    root = build(make_skill, files)
    assert "WFL-2-3" not in codes(root)


def test_2_3_out_of_order(make_skill):
    body = FULL_BODY.replace("## Rules\n\n1. Rule.\n\n", "")
    body = body.replace("## Completion", "## Rules\n\n1. Rule.\n\n"
                        "## Completion")
    root = make_skill({"SKILL.md": skill_md(body)})
    found = findings_for(root, "WFL-2-3")
    assert len(found) == 1 and "Rules" in found[0].message


def test_2_3_optional_and_extra_sections_allowed(make_skill):
    body = FULL_BODY.replace(
        "## Completion",
        "## Plan visualisation\n\nx\n\n## References\n\nx\n\n"
        "## Extra notes\n\nx\n\n## Completion")
    body = body.replace("## Parameters", "## Dependencies\n\nx\n\n"
                        "## Parameters")
    root = make_skill({"SKILL.md": skill_md(body)})
    assert "WFL-2-3" not in codes(root)


def test_2_3_optional_out_of_order(make_skill):
    body = FULL_BODY.replace("## Rules", "## References\n\nx\n\n## Rules")
    root = make_skill({"SKILL.md": skill_md(body)})
    found = findings_for(root, "WFL-2-3")
    assert len(found) == 1 and "'## References'" in found[0].message


def test_2_3_list_item_fence_does_not_hide_sections(make_skill):
    body = FULL_BODY.replace("1. Go.\n", "1. Go:\n2. ```bash\n   echo\n"
                             "   ```\n")
    root = make_skill({"SKILL.md": skill_md(body)})
    assert "WFL-2-3" not in codes(root)


# ---------------------------------------------------------------- WFL-3-6

LOOP_TASKS = [
    task("ingest-input"),
    task("plan-author", deps=["ingest-input"],
         inp={"why": "${task:plan-accept@prev:reason}"}),
    task("plan-review", deps=["plan-author"],
         inp={"plan": "${task:plan-author:plan}"}),
    task("plan-accept", deps=["plan-author", "plan-review"],
         inp={"plan": "${task:plan-author:plan}"}),
]
LOOP_LATCH = [{"task": "plan-accept", "header": "plan-author", "fuel": 3,
               "while_": "${task:plan-accept:decision} == 'revise'"}]


def test_3_6_outflow_through_latch_passes(make_skill):
    g = graph(LOOP_TASKS + [
        task("publish-output", deps=["plan-accept"],
             inp={"plan": "${task:plan-accept:plan}"}),
    ], LOOP_LATCH)
    root = make_skill({"SKILL.md": skill_md(), "loom/graph.yaml": g})
    assert "WFL-3-6" not in codes(root)


def test_3_6_dependency_on_loop_body_flagged(make_skill):
    g = graph(LOOP_TASKS + [
        task("publish-output", deps=["plan-accept", "plan-author"],
             inp={"plan": "${task:plan-accept:plan}"}),
    ], LOOP_LATCH)
    root = make_skill({"SKILL.md": skill_md(), "loom/graph.yaml": g})
    found = findings_for(root, "WFL-3-6")
    assert len(found) == 1 and "plan-author" in found[0].message


def test_3_6_reference_to_loop_body_flagged(make_skill):
    g = graph(LOOP_TASKS + [
        task("publish-output", deps=["plan-accept"],
             inp={"plan": "${task:plan-review:plan}"}),
    ], LOOP_LATCH)
    root = make_skill({"SKILL.md": skill_md(), "loom/graph.yaml": g})
    found = findings_for(root, "WFL-3-6")
    assert len(found) == 1 and "plan-review" in found[0].message


def test_3_6_upstream_inputs_of_region_are_not_region(make_skill):
    # ingest-input feeds the loop; reading it later is not loop outflow.
    g = graph(LOOP_TASKS + [
        task("publish-output", deps=["plan-accept", "ingest-input"],
             inp={"plan": "${task:plan-accept:plan}",
                  "name": "${task:ingest-input:name}"}),
    ], LOOP_LATCH)
    root = make_skill({"SKILL.md": skill_md(), "loom/graph.yaml": g})
    assert "WFL-3-6" not in codes(root)


# ---------------------------------------------------------------- WFL-4-2


def test_4_2_wrong_entry_and_exit_names(make_skill):
    g = graph([
        task("demo-start"),
        task("demo-finish", deps=["demo-start"]),
    ])
    root = make_skill({"SKILL.md": skill_md(), "loom/graph.yaml": g})
    msgs = [f.message for f in findings_for(root, "WFL-4-2")]
    assert len(msgs) == 2
    assert any("entry" in m for m in msgs)
    assert any("exit" in m for m in msgs)


def test_4_2_second_sink_flagged(make_skill):
    g = graph([
        task("ingest-input"),
        task("demo-side", deps=["ingest-input"]),
        task("publish-output", deps=["ingest-input"]),
    ])
    root = make_skill({"SKILL.md": skill_md(), "loom/graph.yaml": g})
    found = findings_for(root, "WFL-4-2")
    assert len(found) == 1 and "demo-side" in found[0].message


def test_4_2_conventional_names_pass(make_skill):
    root = make_skill({"SKILL.md": skill_md(),
                       "loom/graph.yaml": LINEAR_GRAPH})
    assert "WFL-4-2" not in codes(root)


# ---------------------------------------------------------------- WFL-4-3


def test_4_3_non_kebab_id_flagged(make_skill):
    g = graph([
        task("ingest-input"),
        task("summarise", deps=["ingest-input"]),
        task("Demo_Step", deps=["summarise"]),
        task("publish-output", deps=["Demo_Step"]),
    ])
    root = make_skill({"SKILL.md": skill_md(), "loom/graph.yaml": g})
    msgs = [f.message for f in findings_for(root, "WFL-4-3")]
    assert len(msgs) == 2
    assert any("'summarise'" in m for m in msgs)
    assert any("'Demo_Step'" in m for m in msgs)
    assert not any("kebab" in f.message
                   for f in findings_for(root, "WFL-4-1"))


def test_4_3_kebab_ids_pass(make_skill):
    root = make_skill({"SKILL.md": skill_md(),
                       "loom/graph.yaml": LINEAR_GRAPH})
    assert "WFL-4-3" not in codes(root)
    assert not any("kebab" in f.message
                   for f in findings_for(root, "WFL-4-1"))


# ---------------------------------------------------------------- WFL-6-1


def test_6_1_agent_with_message_body_flagged(make_skill):
    root = build(make_skill, linear_files(body_name="message.md.j2"))
    found = findings_for(root, "WFL-6-1")
    assert len(found) == 1 and "prompt.md.j2" in found[0].message
    # `loom validate` alone accepts this shape, hence the custom check.
    assert "WFL-3-4" not in codes(root)


def test_6_1_human_with_prompt_body_flagged(make_skill):
    root = build(make_skill, linear_files(ask_kind="human"))
    found = findings_for(root, "WFL-6-1")
    assert len(found) == 1 and "message.md.j2" in found[0].message


def test_6_1_matching_bodies_pass(make_skill):
    root = build(make_skill, linear_files())
    assert "WFL-6-1" not in codes(root)
    root2 = build(make_skill, linear_files(
        ask_kind="human", body_name="message.md.j2"))
    assert "WFL-6-1" not in codes(root2)


def test_6_1_undeclared_input_field_fails_validate(make_skill):
    root = build(make_skill,
                 linear_files(GOOD_PROMPT + "{{ input.ghost }}\n"))
    msgs = [f.message for f in findings_for(root, "WFL-3-4")]
    assert any("input.ghost" in m for m in msgs)


# ---------------------------------------------------------------- WFL-6-2


def test_6_2_literal_cli_workdir_task_flagged(make_skill):
    prompt = """\
# Ask

```bash
LOOM=~/.kiro/skills/home/loomv2/scripts/loom.sh
$LOOM output init /tmp/demo-run --task demo-ask
```
"""
    root = build(make_skill, linear_files(prompt))
    msgs = [f.message for f in findings_for(root, "WFL-6-2")]
    assert len(msgs) == 3
    assert any("CLI" in m for m in msgs)
    assert any("workdir" in m for m in msgs)
    assert any("task address" in m for m in msgs)


def test_6_2_positional_runtime_fail_task_flagged(make_skill):
    prompt = GOOD_PROMPT + (
        "\nOn failure: `{{ input.__loom.runtime }} runtime fail "
        "\"{{ input.__loom.workdir }}\" demo-ask --message x`\n")
    root = build(make_skill, linear_files(prompt))
    found = findings_for(root, "WFL-6-2")
    assert len(found) == 1 and "task address" in found[0].message


def test_6_2_meta_inputs_and_prose_pass(make_skill):
    prompt = GOOD_PROMPT + (
        "\nWrite only via `loom output init` / `loom output add`; on "
        "failure call `$LOOM runtime fail`.\n"
        "Scratch files go under `/tmp/`.\n"
        "`{{ input.__loom.runtime }} runtime fail "
        "\"{{ input.__loom.workdir }}\" '{{ input.__task.id }}' "
        "--message x`\n")
    root = build(make_skill, linear_files(prompt))
    assert "WFL-6-2" not in codes(root)


def test_6_2_undeclared_meta_fails_validate(make_skill):
    files = linear_files()
    files["loom/demo-ask/io.yaml"] = io_yaml({"name": S}, {"answer": S})
    root = build(make_skill, files)
    msgs = [f.message for f in findings_for(root, "WFL-3-4")]
    assert any("input.__" in m for m in msgs)


# ---------------------------------------------------------------- WFL-7-1


def body_with_bash(script: str) -> str:
    return FULL_BODY.replace("1. Go.\n", f"1. Go:\n   ```bash\n{script}"
                             "   ```\n")


def test_7_1_unprefixed_assignment_flagged(make_skill):
    script = "   WD=/tmp/x\n   export ROOT=~/y\n"
    root = make_skill({"SKILL.md": skill_md(body_with_bash(script),
                                            name="cr-review")})
    msgs = [f.message for f in findings_for(root, "WFL-7-1")]
    assert len(msgs) == 2
    assert any("'WD'" in m for m in msgs)
    assert any("'ROOT'" in m for m in msgs)


def test_7_1_foreign_prefix_flagged(make_skill):
    script = "   PD_OP=create\n"
    root = make_skill({"SKILL.md": skill_md(body_with_bash(script),
                                            name="sifu")})
    assert "WFL-7-1" in codes(root)


def test_7_1_name_prefixes_pass(make_skill):
    script = ("   CR_OP=x\n   CRR_X=1\n   export CRRE_WD=$(mktemp -d)\n"
              "   CR_WD=$($CR_LOOM runtime init \\\n"
              "       --set a=b)\n"
              "   FOO=1 some-cmd --flag\n"
              "   cat <<EOF\n   WD=inside-heredoc\n   EOF\n")
    root = make_skill({"SKILL.md": skill_md(body_with_bash(script),
                                            name="cr-review")})
    assert "WFL-7-1" not in codes(root)


def test_7_1_disambiguator_and_single_word(make_skill):
    root = make_skill({"SKILL.md": skill_md(
        body_with_bash("   SWB_X=1\n"), name="swim-builder")})
    assert "WFL-7-1" not in codes(root)
    root2 = make_skill({"SKILL.md": skill_md(
        body_with_bash("   SIFU_LOOM=x\n   SI_Y=1\n"), name="sifu")},
        name="other")
    assert "WFL-7-1" not in codes(root2)


def test_7_1_non_bash_fence_ignored(make_skill):
    body = FULL_BODY.replace("1. Go.\n", "1. Go:\n   ```text\n   WD=1\n"
                             "   ```\n")
    root = make_skill({"SKILL.md": skill_md(body)})
    assert "WFL-7-1" not in codes(root)


def test_7_1_list_item_fence_checked(make_skill):
    body = FULL_BODY.replace("1. Go.\n", "1. ```bash\n   WD=1\n   ```\n")
    root = make_skill({"SKILL.md": skill_md(body)})
    found = findings_for(root, "WFL-7-1")
    assert len(found) == 1 and "'WD'" in found[0].message


# ---------------------------------------------------------------- WFL-10-4


def test_10_4_workflow_without_graph_flagged_by_3_1(make_skill):
    root = make_skill({"SKILL.md": skill_md()})
    found = findings_for(root, "WFL-3-1")
    assert found and "no loomv2 graph" in found[0].message


def test_10_4_workflow_with_graph_passes_3_1(make_skill):
    root = make_skill({"SKILL.md": skill_md(),
                       "loom/graph.yaml": LINEAR_GRAPH})
    assert "WFL-3-1" not in codes(root)
