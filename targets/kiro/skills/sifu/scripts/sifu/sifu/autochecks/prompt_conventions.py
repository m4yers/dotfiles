"""Automated checks for ``references/prompt-conventions.md``."""

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Tuple

from sifu.autochecks._helpers import Finding, prose_lines, rule

# 40 lines including frontmatter (PMT-3-2).
MAX_LINES = 40
_NUMBERED_RE = re.compile(r"^\s*\d+[.)]\s")


@rule('PMT-2-1')
def rule_2_1_description_trigger(fields: dict) -> List[Finding]:
    """``description`` MUST end with ``Use when`` triggers, not
    ``MUST load whenever``.

    Rule: PMT-2-1
    """
    if "description" not in fields:
        return []
    desc, lineno = fields["description"]
    if "Use when" not in desc or "MUST load" in desc:
        return [("SKILL.md", lineno,
                 "prompt description must end with 'Use when the user says "
                 "\"<phrase>\"' triggers, not 'MUST load whenever'")]
    return []


@rule('PMT-3-1')
def rule_3_1_body_shape(lines: List[str]) -> List[Finding]:
    """Body MUST be ``# <Title>`` then prose paragraphs.

    Rule: PMT-3-1
    """
    content = [(n, t) for n, t in prose_lines(lines) if t.strip()]
    if not content or not content[0][1].startswith("# "):
        n = content[0][0] if content else 0
        return [("SKILL.md", n, "prompt body must start with '# <Title>'")]
    if not any(not t.startswith("#") for _, t in content[1:]):
        return [("SKILL.md", content[0][0],
                 "prompt body has no prose under its H1")]
    return []


@rule('PMT-3-2')
def rule_3_2_length(lines: List[str]) -> List[Finding]:
    """SKILL.md SHOULD be at most ``MAX_LINES`` lines.

    Rule: PMT-3-2
    """
    if len(lines) > MAX_LINES:
        return [("SKILL.md", 0,
                 f"prompt SKILL.md is {len(lines)} lines (max {MAX_LINES})")]
    return []


@rule('PMT-4-1')
def rule_4_1_no_sections(
    headings: List[Tuple[int, int, str]],
) -> List[Finding]:
    """No heading besides the single H1 (Completion is PMT-4-4).

    Rule: PMT-4-1
    """
    findings: List[Finding] = []
    for idx, (n, lvl, text) in enumerate(headings):
        if idx == 0 and lvl == 1:
            continue
        if lvl == 2 and text.strip() == "Completion":
            continue
        findings.append(
            ("SKILL.md", n,
             f"prompt must have no heading besides its H1; found "
             f"'{'#' * lvl} {text}'"))
    return findings


@rule('PMT-4-2')
def rule_4_2_no_steps(lines: List[str]) -> List[Finding]:
    """No numbered steps.

    Rule: PMT-4-2
    """
    return [("SKILL.md", n, "prompt must not contain numbered steps")
            for n, t in prose_lines(lines) if _NUMBERED_RE.match(t)]


@rule('PMT-4-3')
def rule_4_3_single_file(skill_dir: Path) -> List[Finding]:
    """SKILL.md is the only file.

    Rule: PMT-4-3
    """
    return [(p.name, 0,
             f"prompt must contain only SKILL.md; found '{p.name}'")
            for p in sorted(skill_dir.iterdir())
            if p.name != "SKILL.md" and not p.name.startswith(".")]


@rule('PMT-4-4')
def rule_4_4_no_completion(
    headings: List[Tuple[int, int, str]],
) -> List[Finding]:
    """No ``## Completion`` section.

    Rule: PMT-4-4
    """
    return [("SKILL.md", n,
             "prompt must not have a '## Completion' section")
            for n, lvl, text in headings
            if lvl == 2 and text.strip() == "Completion"]
