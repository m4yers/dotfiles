"""Automated checks for ``references/principle-conventions.md``."""

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Tuple

from sifu.autochecks._helpers import Finding, rule

PREFIX = "principle-"
# One sentence stating the rule, then the load trigger (PRN-2-2).
_DESCRIPTION_RE = re.compile(
    r"^(?P<rule>[^.]+(?:\.[^ .][^.]*)*\.) MUST load whenever .+\.$")
# 120 chars: "short" rule sentence; the longest existing one is ~75.
MAX_RULE_SENTENCE = 120
# 25 lines: one screen including frontmatter (PRN-3-2).
MAX_LINES = 25
# Two paragraphs at most under the H1 (PRN-3-1).
MAX_PARAGRAPHS = 2
_RFC_KEYWORD_RE = re.compile(r"\b(MUST|SHOULD|SHALL|MAY|REQUIRED)\b")
_NUMBERED_RE = re.compile(r"^\s*\d+[.)]\s")


def _body(lines: List[str]) -> List[Tuple[int, str]]:
    """``(line_no, text)`` for every line after the frontmatter."""
    if not lines or lines[0].rstrip() != "---":
        return list(enumerate(lines, start=1))
    for i in range(1, len(lines)):
        if lines[i].rstrip() == "---":
            return [(n, t) for n, t in enumerate(lines, start=1) if n > i + 1]
    return []


def _prose(lines: List[str]) -> List[Tuple[int, str]]:
    """Body lines outside fenced code blocks."""
    out, in_code = [], False
    for n, t in _body(lines):
        if t.strip().startswith("```"):
            in_code = not in_code
            continue
        if not in_code:
            out.append((n, t))
    return out


@rule('PRN-2-1')
def rule_2_1_name_prefix(skill_dir: Path, fields: dict) -> List[Finding]:
    """Directory name and ``name`` MUST both start with ``principle-``
    and match.

    Rule: PRN-2-1
    """
    name, lineno = fields.get("name", ("", 0))
    if not name.startswith(PREFIX):
        return [("SKILL.md", lineno,
                 f"principle name '{name}' must start with '{PREFIX}'")]
    if skill_dir.name != name:
        return [("SKILL.md", lineno,
                 f"principle directory '{skill_dir.name}' must match "
                 f"name '{name}'")]
    return []


@rule('PRN-2-2')
def rule_2_2_description_shape(fields: dict) -> List[Finding]:
    """``description`` MUST be one short sentence stating the rule,
    then ``MUST load whenever <condition>.``

    Rule: PRN-2-2
    """
    if "description" not in fields:
        return []
    desc, lineno = fields["description"]
    m = _DESCRIPTION_RE.match(desc)
    if not m:
        return [("SKILL.md", lineno,
                 "principle description must be one sentence stating the "
                 "rule, then 'MUST load whenever <condition>.'")]
    if len(m.group("rule")) > MAX_RULE_SENTENCE:
        return [("SKILL.md", lineno,
                 f"principle rule sentence is {len(m.group('rule'))} chars "
                 f"(max {MAX_RULE_SENTENCE})")]
    return []


@rule('PRN-3-1')
def rule_3_1_body_shape(lines: List[str]) -> List[Finding]:
    """Body MUST be ``# <Title>`` then one or two prose paragraphs.

    Rule: PRN-3-1
    """
    prose = _prose(lines)
    content = [(n, t) for n, t in prose if t.strip()]
    if not content or not content[0][1].startswith("# "):
        n = content[0][0] if content else 0
        return [("SKILL.md", n, "principle body must start with '# <Title>'")]
    paragraphs, in_par = 0, False
    for _, t in prose:
        if not t.strip():
            in_par = False
            continue
        if t.startswith("#"):
            in_par = False
            continue
        if not in_par:
            paragraphs += 1
        in_par = True
    if not 1 <= paragraphs <= MAX_PARAGRAPHS:
        return [("SKILL.md", content[0][0],
                 f"principle body has {paragraphs} paragraphs "
                 f"(expected 1-{MAX_PARAGRAPHS})")]
    return []


@rule('PRN-3-2')
def rule_3_2_length(lines: List[str]) -> List[Finding]:
    """SKILL.md SHOULD fit one screen (``MAX_LINES``).

    Rule: PRN-3-2
    """
    if len(lines) > MAX_LINES:
        return [("SKILL.md", 0,
                 f"principle SKILL.md is {len(lines)} lines "
                 f"(max {MAX_LINES})")]
    return []


@rule('PRN-3-3')
def rule_3_3_natural_language(lines: List[str]) -> List[Finding]:
    """Body MUST be natural language, without RFC 2119 keywords.

    Rule: PRN-3-3
    """
    findings: List[Finding] = []
    for n, t in _prose(lines):
        m = _RFC_KEYWORD_RE.search(re.sub(r"`[^`]*`", "", t))
        if m:
            findings.append(
                ("SKILL.md", n,
                 f"principle body uses RFC 2119 keyword '{m.group(1)}' — "
                 f"state the rule in natural language"))
    return findings


@rule('PRN-4-1')
def rule_4_1_no_sections(
    headings: List[Tuple[int, int, str]],
) -> List[Finding]:
    """No heading besides the single H1 (Completion is PRN-4-4).

    Rule: PRN-4-1
    """
    findings: List[Finding] = []
    for idx, (n, lvl, text) in enumerate(headings):
        if idx == 0 and lvl == 1:
            continue
        if lvl == 2 and text.strip() == "Completion":
            continue
        findings.append(
            ("SKILL.md", n,
             f"principle must have no heading besides its H1; found "
             f"'{'#' * lvl} {text}'"))
    return findings


@rule('PRN-4-2')
def rule_4_2_no_steps(lines: List[str]) -> List[Finding]:
    """No numbered steps or procedures.

    Rule: PRN-4-2
    """
    return [("SKILL.md", n,
             "principle must not contain numbered steps")
            for n, t in _prose(lines) if _NUMBERED_RE.match(t)]


@rule('PRN-4-3')
def rule_4_3_single_file(skill_dir: Path) -> List[Finding]:
    """SKILL.md is the only file.

    Rule: PRN-4-3
    """
    return [(p.name, 0,
             f"principle must contain only SKILL.md; found '{p.name}'")
            for p in sorted(skill_dir.iterdir())
            if p.name != "SKILL.md" and not p.name.startswith(".")]


@rule('PRN-4-4')
def rule_4_4_no_completion(
    headings: List[Tuple[int, int, str]],
) -> List[Finding]:
    """No ``## Completion`` section.

    Rule: PRN-4-4
    """
    return [("SKILL.md", n,
             "principle must not have a '## Completion' section")
            for n, lvl, text in headings
            if lvl == 2 and text.strip() == "Completion"]
