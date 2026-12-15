"""Automated checks for ``references/flow-conventions.md``."""

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Tuple

from sifu.autochecks._helpers import Finding, rule, table_cells

# The flow template is the source of truth for section order (FLW-2-1).
_FLOW_TEMPLATE = (Path(__file__).resolve().parents[4]
                  / "templates" / "skill" / "flow.md.j2")
_SECTION_ORDER = [
    m.group(1).strip()
    for m in re.finditer(r"^## (.+)$",
                         _FLOW_TEMPLATE.read_text(encoding="utf-8"),
                         re.MULTILINE)]

# API table shape (FLW-6-3): header first cell names the call, another
# header cell names its arguments or result.
_API_FIRST_CELLS = {"command", "function", "method", "subcommand"}
_API_ARG_CELLS = {"args", "arguments", "signature", "parameters", "params",
                  "usage", "returns", "output"}


@rule('FLW-2-2')
def rule_2_2_workflow_section(
    headings: List[Tuple[int, int, str]],
) -> List[Finding]:
    """A flow skill MUST have a `## Workflow` section with steps.

    Rule: FLW-2-2
    """
    names = {(lvl, text.strip()) for _, lvl, text in headings}
    if (2, "Workflow") not in names:
        return [("SKILL.md", 0, "flow skill has no `## Workflow`")]
    if not any(lvl == 3 and text.startswith("Step")
               for _, lvl, text in headings):
        return [("SKILL.md", 0,
                 "flow `## Workflow` has no `### Step N` headings")]
    return []


@rule('FLW-2-3')
def rule_2_3_invariants_section(
    headings: List[Tuple[int, int, str]],
) -> List[Finding]:
    """A flow skill MUST have a `## Invariants` section and no `## Rules`.

    Rule: FLW-2-3
    """
    findings: List[Finding] = [
        ("SKILL.md", ln,
         "flow skill has `## Rules` — fold it into `## Invariants`")
        for ln, lvl, text in headings
        if lvl == 2 and text.strip() == "Rules"]
    if not any(lvl == 2 and text.strip() == "Invariants"
               for _, lvl, text in headings):
        findings.append(("SKILL.md", 0,
                         "flow skill has no `## Invariants` section"))
    return findings


@rule('FLW-2-1')
def rule_2_1_section_order(
    headings: List[Tuple[int, int, str]],
) -> List[Finding]:
    """New flow SKILL.md files MUST be rendered from sifu's
    `templates/skill/flow.md.j2`. Section order: Parameters, Aliases,
    Invariants, Workflow, Completion.

    Only the order of the sections present is checked; missing ones
    are FLW-2-2, FLW-2-3 and CMP-1-1.

    Rule: FLW-2-1
    """
    findings: List[Finding] = []
    order = ", ".join(_SECTION_ORDER)
    last = None  # (index, name) of the latest-ordered section so far
    for ln, lvl, text in headings:
        name = text.strip()
        if lvl != 2 or name not in _SECTION_ORDER:
            continue
        idx = _SECTION_ORDER.index(name)
        if last is not None and idx < last[0]:
            findings.append(
                ("SKILL.md", ln,
                 f"`## {name}` comes after `## {last[1]}` — flow "
                 f"sections go in order: {order}"))
        else:
            last = (idx, name)
    return findings


@rule('FLW-6-3')
def rule_6_3_no_api_tables(
    lines: List[str],
    headings: List[Tuple[int, int, str]],
) -> List[Finding]:
    """A flow MUST NOT contain API tables, because that is an
    `interface`.

    Rule: FLW-6-3
    """
    findings: List[Finding] = [
        ("SKILL.md", ln,
         "flow skill has `## API` — API tables belong in an `interface`")
        for ln, lvl, text in headings
        if lvl == 2 and text.strip().lower() == "api"]
    in_code = False
    for i, line in enumerate(lines):
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code or i + 1 >= len(lines):
            continue
        cells = table_cells(line)
        # A header row is a table row followed by a separator row.
        nxt = lines[i + 1]
        if not cells or not nxt.strip().startswith("|") \
                or table_cells(nxt) is not None:
            continue
        names = [c.strip("`* ").lower() for c in cells]
        if names[0] in _API_FIRST_CELLS \
                and any(n in _API_ARG_CELLS for n in names[1:]):
            findings.append(
                ("SKILL.md", i + 1,
                 f"flow skill has an API table (`{cells[0]}` column) — "
                 f"move it to an `interface` skill"))
    return findings
