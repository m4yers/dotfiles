"""Automated checks for rules in ``references/authoring.md``,
``style.md``, ``completion.md`` and ``triggers.md``.

Each function checks one numbered rule. Function name is
``rule_<section>_<rule>_<blurb>`` and the docstring carries a
``Rule:`` reference to ``references/authoring.md:<line>`` (vim
``gf``-friendly).
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import List, Tuple

from sifu.autochecks._helpers import (
    ALIAS_PATTERN, Finding, MIN_PROSE_FILL, TRIGGER_PATTERNS, VALID_TYPES, is_prose, rule,
)
from sifu.utils import SKILLS_ROOT

# 200 chars: one purpose clause plus one `Use when` clause; every
# description loads into each session's catalog.
DESCRIPTION_MAX = 200

# ---------------------------------------------------------------------------
# §1 Directory Structure
# ---------------------------------------------------------------------------


@rule('AUT-1-6')
def rule_1_6_scripts_directory(skill_dir: Path) -> List[Finding]:
    """Scripts MUST live under ``scripts/``, not loose at skill root.

    Rule: AUT-1-6
    """
    findings: List[Finding] = []
    for f in skill_dir.iterdir():
        if (f.is_file() and f.suffix in (".py", ".sh", ".bash")
                and f.name != "SKILL.md"):
            findings.append(
                (f.name, 0,
                 f"script '{f.name}' is in skill root — move to scripts/")
            )
    return findings


def _installed_paths(skill_dir: Path) -> List[Path]:
    """Logical install paths of ``skill_dir`` under ``SKILLS_ROOT``.

    An unresolved absolute path under the root is its own logical
    path. Otherwise every installed skill whose realpath equals
    ``skill_dir``'s is one (dotfiles sources are symlinked in).
    """
    # Lazy: find_skill imports this package's helpers.
    from sifu.tasks import find_skill

    here = Path(os.path.abspath(skill_dir))
    if here != SKILLS_ROOT and here.is_relative_to(SKILLS_ROOT):
        return [here]
    real = os.path.realpath(skill_dir)
    return [Path(s["path"]) for s in find_skill._scan_landscape()["skills"]
            if os.path.realpath(s["path"]) == real]


@rule('AUT-1-1')
def rule_1_1_skill_location(skill_dir: Path) -> List[Finding]:
    """Each skill MUST live under ``~/.kiro/skills/{category}/{skill-name}/``.

    Rule: AUT-1-1
    """
    if _installed_paths(skill_dir):
        return []
    return [("SKILL.md", 0,
             f"skill is not installed under {SKILLS_ROOT} — move it to "
             f"{SKILLS_ROOT}/<category>/<name>/ or symlink it in")]


@rule('AUT-1-2')
def rule_1_2_skill_md_exists(skill_dir: Path) -> List[Finding]:
    """``SKILL.md`` MUST exist at the skill root.

    Rule: AUT-1-2
    """
    if (skill_dir / "SKILL.md").is_file():
        return []
    return [("SKILL.md", 0, "SKILL.md not found — add it at the skill root")]


# Directories pruned when walking a skill for io.yaml files.
_WALK_SKIP = {".venv", "__pycache__", ".git", "node_modules"}
# Top-level dirs holding docs, shapes and fill-in templates (AUT-1-3,
# AUT-1-4, AUT-1-5), not the skill's own tasks: loomv2 ships its io.yaml
# meta-schema in schemas/ and an example skill in references/.
_NOT_TASK_DIRS = {"references", "schemas", "templates"}
# `loom/` or `loom-<name>/` at the skill root (AUT-1-7).
_LOOM_ROOT = re.compile(r"^loom(-.+)?$")


@rule('AUT-1-7')
def rule_1_7_loom_task_roots(skill_dir: Path) -> List[Finding]:
    """Loomv2 task folders MUST live under a loom root at the skill root
    (``loom/``, plus ``loom-<name>/`` for subgraph roots).

    Rule: AUT-1-7
    """
    findings: List[Finding] = []
    for dirpath, dirnames, filenames in os.walk(skill_dir):
        dirnames[:] = sorted(d for d in dirnames if d not in _WALK_SKIP)
        if Path(dirpath) == skill_dir:
            dirnames[:] = [d for d in dirnames if d not in _NOT_TASK_DIRS]
        if "io.yaml" not in filenames:
            continue
        rel = (Path(dirpath) / "io.yaml").relative_to(skill_dir)
        if len(rel.parts) == 3 and _LOOM_ROOT.match(rel.parts[0]):
            continue
        findings.append(
            (str(rel), 0,
             "loom task folder is not at <skill>/loom/<task>/ or "
             "<skill>/loom-<name>/<task>/ — move it there"))
    return findings


@rule('AUT-1-3')
def rule_1_3_md_under_references(skill_dir: Path) -> List[Finding]:
    """Reference docs SHOULD live under ``references/``.

    Rule: AUT-1-3
    """
    findings: List[Finding] = []
    for f in skill_dir.iterdir():
        if (f.is_file() and f.suffix == ".md"
                and f.name != "SKILL.md"):
            findings.append(
                (f.name, 0,
                 f"markdown file '{f.name}' is in skill root — "
                 f"move to references/")
            )
    return findings


@rule('AUT-1-4')
def rule_1_4_schemas_top_level(skill_dir: Path) -> List[Finding]:
    """JSON/YAML schemas MUST live at top-level ``schemas/``,
    not under ``references/``.

    Rule: AUT-1-4
    """
    findings: List[Finding] = []
    refs_dir = skill_dir / "references"
    if not refs_dir.is_dir():
        return findings
    for f in refs_dir.rglob("*"):
        if f.is_file() and f.suffix in (".yaml", ".yml", ".json"):
            findings.append(
                (f"references/{f.relative_to(refs_dir)}", 0,
                 f"schema file '{f.name}' under references/ — "
                 f"move to top-level schemas/")
            )
    return findings


@rule('STY-1-3')
def rule_5_3_no_readme(skill_dir: Path) -> List[Finding]:
    """Skills MUST NOT have a README.md.

    Rule: STY-1-3
    """
    if (skill_dir / "README.md").exists():
        return [
            ("README.md", 0,
             "skills MUST NOT have a README.md — "
             "SKILL.md is the single source of truth")
        ]
    return []


@rule('STY-1-17')
def rule_5_17_no_dependencies_section(
    headings: List[Tuple[int, int, str]],
) -> List[Finding]:
    """SKILL.md SHOULD NOT have a ``## Dependencies`` section.

    Rule: STY-1-17
    """
    return [("SKILL.md", ln,
             "`## Dependencies` duplicates Aliases and steps — remove it")
            for ln, lvl, text in headings
            if lvl == 2 and text.strip() == "Dependencies"]


# ---------------------------------------------------------------------------
# §2 Categories
# ---------------------------------------------------------------------------

# authoring.md §2.1; the category is the directory directly above the
# skill (`home/<name>`, `aws/<category>/<name>`).
CATEGORIES = ("home", "dev", "diagnostics", "util")


@rule('AUT-2-1')
def rule_2_1_category(skill_dir: Path) -> List[Finding]:
    """Skills MUST be placed in one of four categories: ``home/``,
    ``dev/``, ``diagnostics/``, ``util/``.

    Rule: AUT-2-1
    """
    paths = _installed_paths(skill_dir)
    # Not installed at all is AUT-1-1.
    if not paths or any(p.parent.name in CATEGORIES for p in paths):
        return []
    where = ", ".join(str(p.parent.relative_to(SKILLS_ROOT)) or "."
                      for p in paths)
    return [("SKILL.md", 0,
             f"skill category '{where}' is not one of "
             f"{', '.join(CATEGORIES)} — move it under one of them")]


# ---------------------------------------------------------------------------
# §3 Frontmatter
# ---------------------------------------------------------------------------

# Frontmatter fields every skill needs (authoring.md §3.1).
REQUIRED_FIELDS = ("name", "type", "description")


def _blank(fields: dict, key: str) -> bool:
    """True if frontmatter field ``key`` is absent or empty (``""``)."""
    if key not in fields:
        return True
    return fields[key][0].strip().strip("\"'") == ""


@rule('AUT-3-1')
def rule_3_1_required_fields(fields: dict) -> List[Finding]:
    """Frontmatter MUST include ``name``, ``type``, and ``description``.

    Rule: AUT-3-1
    """
    return [("SKILL.md", fields[k][1] if k in fields else 0,
             f"frontmatter field '{k}' is missing or empty — add it")
            for k in REQUIRED_FIELDS if _blank(fields, k)]



@rule('AUT-3-2')
def rule_3_2_name_format(fields: dict) -> List[Finding]:
    """``name`` MUST be 1-64 chars, lowercase letters/digits/hyphens.

    Rule: AUT-3-2
    """
    findings: List[Finding] = []
    # Missing or blank field is AUT-3-1.
    if _blank(fields, "name"):
        return findings
    name, lineno = fields["name"]
    if not re.match(r"^[a-z][a-z0-9-]{0,63}$", name):
        findings.append(
            ("SKILL.md", lineno,
             f"name '{name}' invalid — must be 1-64 chars, "
             f"lowercase letters/digits/hyphens, start with letter")
        )
    return findings


@rule('AUT-3-3')
def rule_3_3_type_values(fields: dict) -> List[Finding]:
    """``type`` MUST be one of interface | tool | workflow | reference | flow |
    principle.

    Rule: AUT-3-3
    """
    findings: List[Finding] = []
    # Missing or blank field is AUT-3-1.
    if _blank(fields, "type"):
        return findings
    typ, lineno = fields["type"]
    if typ not in VALID_TYPES:
        findings.append(
            ("SKILL.md", lineno,
             f"type '{typ}' not valid — must be one of: "
             f"{', '.join(sorted(VALID_TYPES))}")
        )
    return findings


@rule('AUT-3-4')
def rule_3_4_description_length(fields: dict) -> List[Finding]:
    """``description`` MUST be ≤200 chars and include trigger keywords.

    Rule: AUT-3-4
    """
    findings: List[Finding] = []
    # Missing or blank field is AUT-3-1.
    if _blank(fields, "description"):
        return findings
    desc, lineno = fields["description"]
    if len(desc) > DESCRIPTION_MAX:
        findings.append(
            ("SKILL.md", lineno,
             f"description is {len(desc)} chars (max {DESCRIPTION_MAX})")
        )
    if not any(p.search(desc) for p in TRIGGER_PATTERNS):
        findings.append(
            ("SKILL.md", lineno,
             "description has no trigger keywords — add 'Use when ...' "
             "or quoted trigger phrases for routing")
        )
    return findings


@rule('AUT-3-5')
def rule_3_5_description_person(fields: dict) -> List[Finding]:
    """``description`` MUST be in third person (no I/you/my/your).

    Rule: AUT-3-5
    """
    findings: List[Finding] = []
    if "description" not in fields:
        return findings
    desc, lineno = fields["description"]
    lower = desc.lower()
    bad = [
        phrase.strip() for phrase in
        ("i can ", "i help ", "you can ", "use this to ",
         "helps you ", "i will ")
        if phrase in lower
    ]
    if bad:
        findings.append(
            ("SKILL.md", lineno,
             f"description uses first/second-person phrasing "
             f"({', '.join(bad)}) — rewrite in third person")
        )
    return findings


# §3.6 (single-line frontmatter) is enforced inside parse_frontmatter
# in _helpers.py — see the YAML-folding and continuation-line checks
# at lines 79-93 of that module.


# ---------------------------------------------------------------------------
# §9 Trigger Phrase Hygiene (triggers.md)
# ---------------------------------------------------------------------------


@rule('TRG-1-4')
def rule_9_4_description_names_no_skills(fields: dict) -> List[Finding]:
    """``description`` MUST NOT name other installed skills.

    Rule: TRG-1-4
    """
    # Lazy: find_skill imports this package's helpers.
    from sifu.tasks import find_skill

    if "description" not in fields:
        return []
    desc, lineno = fields["description"]
    own = fields.get("name", ("",))[0]
    names = sorted({s["name"] for s in find_skill._scan_landscape()["skills"]
                    if s["name"] != own})
    hits = [n for n in names
            if re.search(rf"(?<![\w/-]){re.escape(n)}(?![\w-])", desc)]
    if not hits:
        return []
    return [("SKILL.md", lineno,
             f"description names other skills ({', '.join(hits)}) — "
             f"route by distinct trigger phrases instead")]


# ---------------------------------------------------------------------------
# §5 Style Guide
# ---------------------------------------------------------------------------


@rule('STY-1-4')
def rule_5_4_constraints_form(
    lines: List[str], filename: str,
) -> List[Finding]:
    """Constraints MUST use RFC 2119 keywords (uppercased), and
    negative constraints MUST carry a "because [reason]" clause.

    Rule: STY-1-4
    """
    findings: List[Finding] = []
    in_code = False
    for i, line in enumerate(lines):
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue

        # Part 1: keywords must be uppercased.
        lower = line.lower()
        if "you must" in lower or "you should" in lower:
            if "you must" in line and "you MUST" not in line:
                findings.append(
                    (filename, i + 1,
                     "RFC 2119: 'must' should be uppercased to 'MUST'")
                )
            if "you should" in line and "you SHOULD" not in line:
                findings.append(
                    (filename, i + 1,
                     "RFC 2119: 'should' should be uppercased to 'SHOULD'")
                )

        # Part 2: negative constraints carry "because".
        if "MUST NOT" in line or "SHOULD NOT" in line:
            window = [line]
            j = i + 1
            while j < len(lines):
                nxt = lines[j]
                if not nxt.strip():
                    break
                if (nxt.lstrip().startswith("- ")
                        and not nxt.startswith(" ")):
                    break
                window.append(nxt)
                j += 1
            if "because" not in " ".join(window).lower():
                findings.append(
                    (filename, i + 1,
                     "negative constraint lacks 'because [reason]'")
                )
    return findings


@rule('STY-1-7')
def rule_5_7_line_widths(
    lines: List[str], filename: str,
) -> List[Finding]:
    """Prose fills ≥75 chars and wraps at 80; tables ≤100 chars.

    Rule: STY-1-7
    """
    findings: List[Finding] = []
    in_code_block = False
    in_frontmatter = False

    for i, line in enumerate(lines):
        lineno = i + 1
        stripped = line.rstrip()

        if lineno == 1 and stripped == "---":
            in_frontmatter = True
            continue
        if in_frontmatter:
            if stripped == "---":
                in_frontmatter = False
            continue

        if stripped.startswith("```"):
            in_code_block = not in_code_block
            continue
        if in_code_block:
            continue

        line_len = len(stripped)

        if stripped.startswith("|"):
            if line_len > 100:
                findings.append(
                    (filename, lineno,
                     f"table line is {line_len} chars (max 100)")
                )
            continue

        if (stripped.startswith("-") or stripped.startswith("*")
                or re.match(r'^\d+\.\s', stripped)):
            if line_len > 80:
                findings.append(
                    (filename, lineno,
                     f"list item line is {line_len} chars (max 80)")
                )
            continue
        if (stripped.startswith("#") or stripped == ""
                or stripped.startswith("  ")
                or stripped.startswith(">")):
            continue

        if line_len > 80:
            findings.append(
                (filename, lineno,
                 f"prose line is {line_len} chars (max 80)")
            )

        if line_len < MIN_PROSE_FILL and is_prose(stripped):
            for j in range(i + 1, len(lines)):
                nxt = lines[j].rstrip()
                if nxt == "":
                    break
                if nxt.startswith("```"):
                    break
                if is_prose(nxt):
                    first_word = nxt.split()[0] if nxt.split() else ""
                    if line_len + 1 + len(first_word) > 80:
                        break
                    findings.append(
                        (filename, lineno,
                         f"prose line is {line_len} chars "
                         f"(min fill {MIN_PROSE_FILL}) — "
                         f"reflow paragraph")
                    )
                break
    return findings


@rule('STY-1-9')
def rule_5_9_emphasis_stacking(
    lines: List[str], filename: str,
) -> List[Finding]:
    """RFC 2119 keywords MUST stand alone, no CRITICAL/IMPORTANT prefix.

    Rule: STY-1-9
    """
    findings: List[Finding] = []
    in_code_block = False
    pattern = re.compile(
        r'\b(CRITICAL|IMPORTANT|ALWAYS|NEVER)\b[:\s]+'
        r'.*\b(MUST|SHOULD|MAY)\b',
        re.IGNORECASE,
    )
    for i, line in enumerate(lines):
        if line.strip().startswith("```"):
            in_code_block = not in_code_block
            continue
        if in_code_block:
            continue
        if pattern.search(line):
            findings.append(
                (filename, i + 1,
                 "emphasis stacking — remove CRITICAL/IMPORTANT/"
                 "ALWAYS/NEVER prefix before RFC2119 keyword")
            )
    return findings


@rule('STY-1-12')
def rule_5_12_references_reachable(
    skill_dir: Path, refs_dir: Path,
) -> List[Finding]:
    """Every ``references/*.md`` MUST be reachable from SKILL.md.

    Rule: STY-1-12
    """
    findings: List[Finding] = []
    all_refs = {
        p.name for p in refs_dir.iterdir() if p.suffix == ".md"
    }
    if not all_refs:
        return findings

    link_re = re.compile(r'\[[^\]]*\]\(([^)]+)\)')
    backtick_re = re.compile(
        r'`((?:\.\.?/)?references/[^`\s]+\.md)`'
    )
    reachable: set = set()
    queue: List[Path] = [skill_dir / "SKILL.md"]
    visited: set = set()
    dangling: dict = {}

    while queue:
        cur = queue.pop(0)
        if cur in visited or not cur.exists():
            continue
        visited.add(cur)
        try:
            text = cur.read_text(encoding="utf-8")
        except OSError:
            continue
        in_refs_dir = cur.parent == refs_dir
        source_display = (
            "SKILL.md" if cur == skill_dir / "SKILL.md"
            else f"references/{cur.name}"
        )
        pairs = []
        for idx, line in enumerate(text.splitlines(), 1):
            for m in link_re.finditer(line):
                pairs.append((idx, m.group(1)))
            for m in backtick_re.finditer(line):
                pairs.append((idx, m.group(1)))
        for line_no, href in pairs:
            href = href.split("#", 1)[0].strip()
            if not href or href.startswith(
                ("http://", "https://", "mailto:")
            ):
                continue
            parts = href.split("/")
            fname = None
            if "references" in parts:
                idx = parts.index("references")
                if idx + 1 < len(parts):
                    fname = parts[idx + 1]
            elif (in_refs_dir and len(parts) == 1
                    and parts[0].endswith(".md")):
                fname = parts[0]
            if not fname:
                continue
            if fname in all_refs:
                reachable.add(fname)
                queue.append(refs_dir / fname)
            else:
                dangling.setdefault(
                    fname, (source_display, line_no)
                )

    for name in sorted(all_refs - reachable):
        findings.append(
            (f"references/{name}", 0,
             "reference file not reachable from SKILL.md "
             "via markdown links (chains allowed, but every "
             "reference MUST be reachable)")
        )
    for fname in sorted(dangling):
        src, line_no = dangling[fname]
        findings.append(
            (src, line_no,
             f"dangling reference: `references/{fname}` "
             f"is mentioned but does not exist")
        )
    return findings


@rule('STY-1-13')
def rule_5_13_toc_long_files(
    ref_lines: List[str], filename: str,
) -> List[Finding]:
    """Reference files >100 lines SHOULD start with a table of contents.

    Rule: STY-1-13
    """
    findings: List[Finding] = []
    if len(ref_lines) <= 100:
        return findings
    has_toc = False
    # 30 lines covers the conventional TOC region after frontmatter and
    # intro prose.
    for rl in ref_lines[:30]:
        low = rl.lower()
        if ("contents" in low or "toc" in low
                or "table of contents" in low):
            has_toc = True
            break
    if not has_toc:
        findings.append(
            (filename, 0,
             "reference file >100 lines has no table of contents")
        )
    return findings


# ---------------------------------------------------------------------------
# §6 Completion Status
# ---------------------------------------------------------------------------


@rule('CMP-1-1')
def rule_6_1_completion_section(lines: List[str]) -> List[Finding]:
    """Every skill MUST end with a ``## Completion`` section.

    Rule: CMP-1-1
    """
    findings: List[Finding] = []
    for line in lines:
        if line.strip().startswith("## Completion"):
            return findings
    findings.append(
        ("SKILL.md", 0, "Missing '## Completion' section")
    )
    return findings


@rule('CMP-1-2')
def rule_6_2_completion_statuses(lines: List[str]) -> List[Finding]:
    """Completion section MUST contain a table with all four
    statuses: DONE, DONE_WITH_CONCERNS, BLOCKED, NEEDS_CONTEXT.

    Rule: CMP-1-2
    """
    findings: List[Finding] = []
    completion_line = None
    for i, line in enumerate(lines):
        if line.strip().startswith("## Completion"):
            completion_line = i + 1
            break
    if completion_line is None:
        return findings

    # Walk forward from the heading to collect table rows until
    # the next `## ` heading or EOF.
    table_lines = []
    for i in range(completion_line, len(lines)):
        if (lines[i].strip().startswith("## ")
                and i > completion_line):
            break
        if lines[i].strip().startswith("|"):
            table_lines.append(lines[i])
    if not table_lines:
        findings.append(
            ("SKILL.md", completion_line,
             "Completion section has no status table")
        )
        return findings

    table_text = "\n".join(table_lines)
    required = ["DONE", "DONE_WITH_CONCERNS", "BLOCKED", "NEEDS_CONTEXT"]
    missing = [s for s in required if s not in table_text]
    if missing:
        findings.append(
            ("SKILL.md", completion_line,
             f"Completion table missing statuses: "
             f"{', '.join(missing)}")
        )
    return findings


# ---------------------------------------------------------------------------
# §7 Handle Policy
# ---------------------------------------------------------------------------


@rule('STY-2-1')
def rule_7_1_no_other_aliases(
    lines: List[str], filename: str,
) -> List[Finding]:
    """Skill files MUST NOT contain other people's @aliases.

    Rule: STY-2-1
    """
    findings: List[Finding] = []
    known_safe = {
        "@param", "@return", "@returns", "@see", "@throws",
        "@type", "@example", "@deprecated", "@override",
        "@since", "@version", "@author", "@todo", "@note",
        "@brief", "@file", "@class", "@interface",
        "@section", "@subsection", "@page", "@ref",
    }
    in_code_block = False
    for i, line in enumerate(lines):
        if line.strip().startswith("```"):
            in_code_block = not in_code_block
            continue
        if in_code_block:
            continue
        for match in ALIAS_PATTERN.finditer(line):
            alias = match.group(0)
            if alias.lower() not in known_safe:
                findings.append(
                    (filename, i + 1,
                     f"possible alias '{alias}' — "
                     f"verify handle policy")
                )
    return findings


# ---------------------------------------------------------------------------
# §5.15 Orphan files
# ---------------------------------------------------------------------------


# Filenames that are infrastructure, not skill artefacts; never
# flagged as orphans regardless of references.
_ORPHAN_EXCLUDE = {
    "__init__.py",
    "__main__.py",
    "pyproject.toml",
    "uv.lock",
    "check.j2",         # base template extended by all checks
}


def _read_safe(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


@rule('STY-1-15')
def rule_5_15_no_orphans(skill_dir: Path) -> List[Finding]:
    """Files under ``scripts/``, ``schemas/``, ``templates/`` MUST be
    referenced by SKILL.md, scripts, prompts, or plan code; orphans
    are dead code.

    Heuristic: a candidate file is orphaned when neither its full
    name nor its base name appears anywhere in the union of all
    text under ``SKILL.md``, ``scripts/`` (excluding ``.venv``),
    ``references/``, and ``templates/`` (with the candidate's own
    text removed from the haystack to avoid self-reference).

    Rule: STY-1-15
    """
    findings: List[Finding] = []

    # Build the haystack: every searchable text in the skill dir.
    haystack_parts: list[str] = []
    # loom*/ roots hold loomv2 task bodies (tool.sh, prompts) that
    # reference scripts, schemas, and templates.
    text_dirs = [
        skill_dir / "scripts",
        skill_dir / "references",
        skill_dir / "templates",
        *sorted(skill_dir.glob("loom*")),
    ]
    skill_md = skill_dir / "SKILL.md"
    if skill_md.exists():
        haystack_parts.append(_read_safe(skill_md))
    for d in text_dirs:
        if not d.is_dir():
            continue
        for p in d.rglob("*"):
            if not p.is_file():
                continue
            # Skip vendored deps and bytecode.
            if any(part in {".venv", "__pycache__"} for part in p.parts):
                continue
            if p.suffix in (".py", ".sh", ".bash", ".j2",
                            ".md", ".yaml", ".yml", ".json", ".toml"):
                haystack_parts.append(_read_safe(p))

    # Candidate orphans: schemas, check templates (non-base), skill
    # templates, scripts.
    candidates: list[tuple[str, Path]] = []

    schemas_dir = skill_dir / "schemas"
    if schemas_dir.is_dir():
        for s in schemas_dir.rglob("*.yaml"):
            candidates.append(("schemas", s))

    checks_dir = skill_dir / "templates" / "checks"
    if checks_dir.is_dir():
        for t in checks_dir.rglob("*.j2"):
            if "_meta" in t.parts:
                continue
            candidates.append(("templates/checks", t))

    skill_tmpl_dir = skill_dir / "templates" / "skill"
    if skill_tmpl_dir.is_dir():
        for t in skill_tmpl_dir.rglob("*.j2"):
            candidates.append(("templates/skill", t))

    scripts_dir = skill_dir / "scripts"
    if scripts_dir.is_dir():
        for s in scripts_dir.iterdir():
            if not s.is_file():
                continue
            if s.suffix not in (".py", ".sh", ".bash"):
                continue
            candidates.append(("scripts", s))

    for kind, path in candidates:
        if path.name in _ORPHAN_EXCLUDE:
            continue
        own = _read_safe(path)
        # Subtract the file's own content so self-references don't
        # mask orphan status.
        hay = "\n".join(p for p in haystack_parts if p != own)
        if path.name not in hay and path.stem not in hay:
            rel = path.relative_to(skill_dir)
            findings.append(
                (str(rel), 0,
                 f"orphan file '{path.name}' — not referenced "
                 f"by SKILL.md, scripts, or templates")
            )
    return findings
