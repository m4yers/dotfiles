"""Automated checks for ``references/workflow-conventions.md``."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import yaml
from typing import List, Tuple

from sifu.autochecks._helpers import Finding, rule
from sifu.utils import SKILLS_ROOT


@rule('WFL-2-2')
def rule_2_2_activity_pattern(
    lines: List[str],
    headings: List[Tuple[int, int, str]],
) -> List[Finding]:
    """Each step MUST start with ``activity set`` containing a target.

    The template enforces the pattern; this rule lints hand-edited
    SKILL.md files for conformance.

    Rule: WFL-2-2
    """
    findings: List[Finding] = []
    step_headings = [
        h for h in headings
        if h[1] == 3 and re.match(r"^(Step\s+)?\d+", h[2])
    ]
    for ph_lineno, _, ph_text in step_headings:
        found_activity = False
        has_target = False
        # 15 lines is the typical max distance between a step heading and
        # its `activity set` line.
        search_end = min(ph_lineno + 15, len(lines))
        for j in range(ph_lineno, search_end):
            if "activity set" in lines[j]:
                found_activity = True
                if re.search(
                    r'activity set "[^"]*\([^)]+\)', lines[j],
                ):
                    has_target = True
                break
            if (j > ph_lineno
                    and lines[j].strip().startswith("#")):
                break
        if not found_activity:
            findings.append(
                ("SKILL.md", ph_lineno,
                 f"step '{ph_text}' does not start with "
                 f"tiling activity set")
            )
        elif not has_target:
            findings.append(
                ("SKILL.md", ph_lineno,
                 f"step '{ph_text}' activity label missing "
                 f"target — use \"skill(<target>): Step\"")
            )
    return findings


@rule('WFL-8-2')
def rule_8_2_max_substeps(
    lines: List[str],
    headings: List[Tuple[int, int, str]],
) -> List[Finding]:
    """Each step MUST have at most 5 numbered sub-steps.

    Rule: WFL-8-2
    """
    findings: List[Finding] = []
    step_headings = [
        h for h in headings
        if h[1] == 3 and re.match(r"^(Step\s+)?\d+", h[2])
    ]
    for idx, (ph_lineno, _, ph_text) in enumerate(step_headings):
        if idx + 1 < len(step_headings):
            step_end = step_headings[idx + 1][0] - 1
        else:
            step_end = len(lines)
        substep_count = 0
        in_code = False
        for j in range(ph_lineno, step_end):
            ln = lines[j]
            if ln.strip().startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                continue
            if ln.strip().startswith("## "):
                break
            if re.match(r"^\d+\.\s", ln):
                substep_count += 1
        if substep_count > 5:
            findings.append(
                ("SKILL.md", ph_lineno,
                 f"step '{ph_text}' has {substep_count} "
                 f"sub-steps (max 5)")
            )
    return findings


# Loomv2 CLI shim (sibling skill).
LOOM_SH = SKILLS_ROOT / "home" / "loomv2" / "scripts" / "loom.sh"

# Body file per task kind (loomv2 references/guide.md §1).
_BODY_FILES = {
    "tool": ("tool.py", "tool.sh"),
    "agent": ("prompt.md.j2",),
    "human": ("message.md.j2",),
}

# Domain-prefixed kebab task id (workflow-conventions §4.3).
TASK_ID = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9{}]+)+$")

# 120s — `loom validate` loads and projects every io.yaml; a
# timeout past two minutes means a hung uv sync, not a slow graph.
_VALIDATE_TIMEOUT = 120


def _graph_files(skill_dir: Path) -> List[Path]:
    return sorted(skill_dir.glob("loom*/graph*.yaml"))


def _is_legacy_loom(skill_dir: Path) -> bool:
    skill_md = skill_dir / "SKILL.md"
    text = skill_md.read_text(encoding="utf-8") if skill_md.exists() else ""
    if "skills/home/loom/scripts/loom.sh" in text:
        return True
    for py in (skill_dir / "scripts").rglob("plan.py") if (
            skill_dir / "scripts").is_dir() else []:
        if ".venv" in py.parts:
            continue
        if re.search(r"^from loom import", py.read_text(encoding="utf-8"),
                     re.MULTILINE):
            return True
    return False


@rule('WFL-3-1')
def rule_3_1_loomv2_driver(skill_dir: Path) -> List[Finding]:
    """Workflow skills MUST be driven by a loomv2 graph; legacy
    loom skills SHOULD migrate.

    Rule: WFL-3-1
    """
    if _graph_files(skill_dir):
        return []
    if _is_legacy_loom(skill_dir):
        return [("SKILL.md", 0,
                 "workflow driven by legacy loom — migrate to a "
                 "loomv2 `loom/graph.yaml`")]
    return [("SKILL.md", 0,
             "workflow skill has no loomv2 graph (`loom*/graph*.yaml`)"
             " — use `type: flow` for prose-step workflows")]


@rule('WFL-3-4')
def rule_3_4_graphs_validate(skill_dir: Path) -> List[Finding]:
    """Every graph file MUST pass `$LOOM validate`.

    Rule: WFL-3-4
    """
    findings: List[Finding] = []
    graphs = _graph_files(skill_dir)
    if graphs and not LOOM_SH.is_file():
        return [("SKILL.md", 0,
                 f"loomv2 CLI not found at {LOOM_SH} — graphs not validated")]
    for graph in graphs:
        rel = str(graph.relative_to(skill_dir))
        try:
            proc = subprocess.run(
                [str(LOOM_SH), "validate", str(skill_dir),
                 "--graph", str(graph)],
                capture_output=True, text=True, check=False,
                timeout=_VALIDATE_TIMEOUT,
            )
        except subprocess.TimeoutExpired:
            findings.append((rel, 0, "`loom validate` timed out"))
            continue
        if proc.returncode != 0:
            tail = (proc.stderr or proc.stdout).strip().splitlines()
            msg = tail[-1] if tail else "non-zero exit"
            findings.append((rel, 0, f"`loom validate` failed: {msg}"))
    return findings


@rule('WFL-4-1')
def rule_4_1_task_folder_alignment(skill_dir: Path) -> List[Finding]:
    """Every task folder MUST back a graph entry (id or `ref`),
    carry `io.yaml`, and carry exactly the body file its kind
    needs.

    Rule: WFL-4-1
    """
    findings: List[Finding] = []
    roots: dict = {}
    for graph in _graph_files(skill_dir):
        try:
            data = yaml.safe_load(graph.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError as exc:
            findings.append((str(graph.relative_to(skill_dir)), 0,
                             f"graph is not valid YAML: {exc}"))
            continue
        used = roots.setdefault(graph.parent, set())
        for entry in data.get("tasks") or []:
            tid = entry.get("id", "")
            kind = entry.get("kind", "")
            if kind == "subgraph":
                continue
            used.add(entry.get("ref") or tid)
    for root, used in roots.items():
        for folder in sorted(p for p in root.iterdir() if p.is_dir()):
            if folder.name.startswith(("_", ".")):
                continue
            rel = str(folder.relative_to(skill_dir))
            if folder.name not in used:
                findings.append((rel, 0,
                                 f"task folder '{folder.name}' is not "
                                 f"used by any graph"))
            if not (folder / "io.yaml").is_file():
                findings.append((rel, 0,
                                 "task folder has no io.yaml"))
            bodies = [b for names in _BODY_FILES.values() for b in names
                      if (folder / b).is_file()]
            if len(bodies) != 1:
                findings.append((rel, 0,
                                 f"task folder must hold exactly one body "
                                 f"file, found {bodies or 'none'}"))
    return findings


@rule('WFL-8-1')
def rule_8_1_descriptive_step_name(
    headings: List[Tuple[int, int, str]],
) -> List[Finding]:
    """Each step MUST have a descriptive name after the number
    (e.g., "Step 1: Setup & Checkout"), not just "Step 1".

    Rule: WFL-8-1
    """
    findings: List[Finding] = []
    step_re = re.compile(r"^(?:Step\s+)?(\d+)(?::\s*(.+))?\s*$")
    for ph_lineno, level, text in headings:
        if level != 3:
            continue
        m = step_re.match(text)
        if not m:
            continue
        name = (m.group(2) or "").strip()
        if not name:
            findings.append(
                ("SKILL.md", ph_lineno,
                 f"step heading '{text}' has no descriptive name "
                 f"after the number")
            )
    return findings


# ---------------------------------------------------------------------------
# Graph structure (§3.6, §4.2, §4.3, §6.1)
# ---------------------------------------------------------------------------

# sifu's workflow SKILL.md template (workflow-conventions §2.1).
_WORKFLOW_TEMPLATE = (Path(__file__).resolve().parents[4]
                      / "templates" / "skill" / "workflow.md.j2")

# Cross-task reference `${task:<addr>...}` / `${task_path:<addr>}`;
# `$${...}` is the literal escape (loomv2 references/grammar.md).
_TASK_REF = re.compile(r"(?<!\$)\$\{task(?:_path)?:([^}:@]+)(@[^}:]*)?")


def _load_graphs(skill_dir: Path) -> List[Tuple[str, dict]]:
    """``(skill-relative path, parsed graph)`` per graph file; files
    that do not parse are skipped (WFL-4-1 reports them)."""
    out = []
    for graph in _graph_files(skill_dir):
        try:
            data = yaml.safe_load(graph.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError:
            continue
        if isinstance(data, dict):
            out.append((str(graph.relative_to(skill_dir)), data))
    return out


def _tasks(data: dict) -> List[dict]:
    return [t for t in data.get("tasks") or []
            if isinstance(t, dict) and t.get("id")]


def _strings(value) -> List[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [s for v in value.values() for s in _strings(v)]
    if isinstance(value, list):
        return [s for v in value for s in _strings(v)]
    return []


def _deps(task: dict) -> List[str]:
    return [str(d) for key in ("depends_on_all", "depends_on_any")
            for d in task.get(key) or []]


def _refs(task: dict, rounds: bool) -> List[str]:
    """Root task ids ``task`` references; ``rounds`` keeps the
    ``@prev`` / ``@<k>`` loop-round references."""
    out = []
    for text in _strings({k: v for k, v in task.items()
                          if k not in ("id", "ref", "kind", "root")}):
        for m in _TASK_REF.finditer(text):
            if m.group(2) and not rounds:
                continue
            out.append(m.group(1).strip().split("/")[0])
    return out


@rule('WFL-3-6')
def rule_3_6_loop_outflow_via_latch(skill_dir: Path) -> List[Finding]:
    """Loop outflow MUST leave through the latch.

    The loop region of a latch is every task downstream of its header
    and upstream of its latch task (inclusive), over dependency edges
    and non-round references. A task outside the region that depends
    on or references a region task other than the latch is a leak.

    Rule: WFL-3-6
    """
    findings: List[Finding] = []
    for rel, data in _load_graphs(skill_dir):
        tasks = _tasks(data)
        ids = {t["id"] for t in tasks}
        uses = {t["id"]: {u for u in _deps(t) + _refs(t, rounds=False)
                          if u in ids} for t in tasks}
        users: dict = {i: set() for i in ids}
        for tid, used in uses.items():
            for u in used:
                users[u].add(tid)

        def reach(start: str, step: dict) -> set:
            seen, todo = {start}, [start]
            while todo:
                for nxt in step[todo.pop()]:
                    if nxt not in seen:
                        seen.add(nxt)
                        todo.append(nxt)
            return seen

        for latch in data.get("latches") or []:
            if not isinstance(latch, dict):
                continue
            ltask, header = latch.get("task"), latch.get("header")
            if ltask not in ids or header not in ids:
                continue
            region = reach(header, users) & reach(ltask, uses)
            for tid in sorted(ids - region):
                for u in sorted(uses[tid] & (region - {ltask})):
                    findings.append(
                        (rel, 0,
                         f"task '{tid}' reads loop-body task '{u}' of "
                         f"latch '{ltask}' — route the value out "
                         f"through the latch"))
    return findings


@rule('WFL-4-2')
def rule_4_2_entry_exit_names(skill_dir: Path) -> List[Finding]:
    """The entry task SHOULD be `ingest-input` and the exit
    `publish-output`.

    Entry tasks have no dependencies; exit tasks are neither depended
    on nor referenced by another task.

    Rule: WFL-4-2
    """
    findings: List[Finding] = []
    for rel, data in _load_graphs(skill_dir):
        tasks = _tasks(data)
        entries = {t["id"] for t in tasks if not _deps(t)}
        used = {u for t in tasks for u in _deps(t) + _refs(t, rounds=True)
                if u != t["id"]}
        exits = {t["id"] for t in tasks} - used
        if entries != {"ingest-input"}:
            findings.append(
                (rel, 0,
                 f"entry tasks are {sorted(entries)} — the only task "
                 f"without dependencies should be 'ingest-input'"))
        if exits != {"publish-output"}:
            findings.append(
                (rel, 0,
                 f"exit tasks are {sorted(exits)} — the only task no "
                 f"other task consumes should be 'publish-output'"))
    return findings


@rule('WFL-4-3')
def rule_4_3_task_id_kebab(skill_dir: Path) -> List[Finding]:
    """Task ids other than `ingest-input` / `publish-output` MUST be
    domain-prefixed kebab (`<domain>-<action>`).

    Rule: WFL-4-3
    """
    findings: List[Finding] = []
    for rel, data in _load_graphs(skill_dir):
        for task in _tasks(data):
            tid = str(task["id"])
            if tid not in ("ingest-input", "publish-output") and \
                    not TASK_ID.match(tid):
                findings.append((rel, 0,
                                 f"task id '{tid}' is not domain-prefixed "
                                 f"kebab — rename to <domain>-<action>"))
    return findings


@rule('WFL-6-1')
def rule_6_1_prompt_body_per_kind(skill_dir: Path) -> List[Finding]:
    """Each agent task MUST ship `prompt.md.j2`, each human task
    `message.md.j2`, in its task folder.

    The other half (templates render only declared `input.<field>`
    names) is enforced by `loom validate` in rule_3_4_graphs_validate.

    Rule: WFL-6-1
    """
    findings: List[Finding] = []
    seen: set = set()
    for graph in _graph_files(skill_dir):
        try:
            data = yaml.safe_load(graph.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError:
            continue
        if not isinstance(data, dict):
            continue
        for task in _tasks(data):
            if task.get("kind") not in ("agent", "human"):
                continue
            body = _BODY_FILES[task["kind"]]
            folder = graph.parent / str(task.get("ref") or task["id"])
            key = (folder, body[0])
            if key in seen or not folder.is_dir():
                continue
            seen.add(key)
            if not (folder / body[0]).is_file():
                findings.append(
                    (str(folder.relative_to(skill_dir)), 0,
                     f"{task['kind']} task folder has no {body[0]} — "
                     f"rename or add the {task['kind']} body"))
    return findings


# ---------------------------------------------------------------------------
# SKILL.md shape (§2.3, §7.1)
# ---------------------------------------------------------------------------

def _template_sections() -> List[Tuple[str, bool]]:
    """``(H2 text, required)`` in template order; H2s inside a
    ``{% if %}`` block are optional."""
    if not _WORKFLOW_TEMPLATE.is_file():
        return []
    body = re.sub(r"\{#.*?#\}", "",
                  _WORKFLOW_TEMPLATE.read_text(encoding="utf-8"), flags=re.S)
    out, depth = [], 0
    for line in body.splitlines():
        depth += len(re.findall(r"\{%-?\s*if\b", line))
        depth -= len(re.findall(r"\{%-?\s*endif\b", line))
        if line.startswith("## "):
            out.append((line[3:].strip(), depth == 0))
    return out


# Code fence opener/closer, also as the first content of a list item
# (`3. ```bash`), which `get_headings` does not recognise.
_FENCE = re.compile(r"^\s*(?:(?:\d+\.|[-*+])\s+)?```(.*)$")


def _fenced(lines: List[str]) -> List[Tuple[int, str, str]]:
    """``(1-based line, text, fence info)`` per line; info is the
    opening fence's language inside a fence, None outside."""
    out, info = [], None
    for i, line in enumerate(lines):
        m = _FENCE.match(line)
        if m:
            info = m.group(1).strip() if info is None else None
            out.append((i + 1, line, None))
            continue
        out.append((i + 1, line, info))
    return out


# Template helper section -> task kind it drives. A graph without that
# kind needs no helper, so its absence is not a missing section.
_HELPER_KIND = {"helper: dispatch agent task": "agent",
                "helper: drive human gate": "human"}


def _graph_kinds(skill_dir: Path) -> set:
    """Task kinds across the skill's graphs, following subgraph
    ``graph:`` files and ``root:`` dirs (the host drives their tasks)."""
    kinds: set = set()
    todo = [g.resolve() for g in _graph_files(skill_dir)]
    seen: set = set()
    while todo:
        graph = todo.pop()
        if graph in seen or not graph.is_file():
            continue
        seen.add(graph)
        try:
            data = yaml.safe_load(graph.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError:
            continue
        for task in _tasks(data) if isinstance(data, dict) else []:
            kinds.add(task.get("kind"))
            if task.get("graph"):
                todo.append((graph.parent / str(task["graph"])).resolve())
            elif task.get("root"):
                todo.append((graph.parent / str(task["root"])
                             / "graph.yaml").resolve())
    return kinds


@rule('WFL-2-3')
def rule_2_3_template_section_order(
    lines: List[str], skill_dir: Path,
) -> List[Finding]:
    """SKILL.md MUST carry the template's sections in the template's
    order (other H2s are allowed). A helper section is required only
    when the graphs hold its task kind. The activity half of the rule
    is WFL-2-2.

    Rule: WFL-2-3
    """
    findings: List[Finding] = []
    sections = _template_sections()
    kinds = _graph_kinds(skill_dir)
    order = {text.lower(): i for i, (text, _) in enumerate(sections)}
    h2 = [(ln, text[3:].strip()) for ln, text, info in _fenced(lines)
          if info is None and text.startswith("## ")]
    present = {text.lower() for _, text in h2}
    for text, required in sections:
        needs = _HELPER_KIND.get(text.lower())
        if needs and needs not in kinds:
            continue
        if required and text.lower() not in present:
            findings.append(("SKILL.md", 0,
                             f"missing template section '## {text}'"))
    known = [(ln, text, order[text.lower()]) for ln, text in h2
             if text.lower() in order]
    in_order = _longest_ordered(known)
    for k, (ln, text, _) in enumerate(known):
        if k not in in_order:
            findings.append(("SKILL.md", ln,
                             f"section '## {text}' is out of template "
                             f"order — move it to follow "
                             f"workflow.md.j2"))
    return findings


def _longest_ordered(items: List[Tuple[int, str, int]]) -> set:
    """Positions of a longest subsequence with non-decreasing template
    index; the rest are the misplaced sections."""
    best: List[List[int]] = []
    for k, (_, _, idx) in enumerate(items):
        prev = max((b for b in best if items[b[-1]][2] <= idx),
                   key=len, default=[])
        best.append(prev + [k])
    return set(max(best, key=len, default=[]))


# Standalone shell assignment: `[export ]NAME=` at line start.
_ASSIGN = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)=(.*)$")
_HEREDOC = re.compile(r"<<-?\s*['\"]?([A-Za-z_]\w*)['\"]?")


def _value_end(text: str) -> int:
    """Index just past the shell word starting at ``text[0]``, or -1
    when the word runs past the end of the line (open quote/paren)."""
    i, stack = 0, []
    while i < len(text):
        c = text[i]
        if stack and stack[-1] == "'":
            if c == "'":
                stack.pop()
        elif c == "\\":
            i += 1
        elif stack and stack[-1] == '"' and c == '"':
            stack.pop()
        elif c in "'\"" and (not stack or stack[-1] != '"' or c == '"'):
            stack.append(c)
        elif c == "$" and text[i + 1:i + 2] in ("(", "{"):
            stack.append(")" if text[i + 1] == "(" else "}")
            i += 1
        elif stack and c == stack[-1]:
            stack.pop()
        elif stack and stack[-1] in ")}" and c == "(":
            stack.append(")")
        elif not stack and c.isspace():
            return i
        i += 1
    return i if not stack else -1


def _standalone_assignments(lines: List[str]) -> List[Tuple[int, str]]:
    """``(1-based line, name)`` per standalone assignment in bash
    fences, skipping heredoc bodies and `NAME=x cmd` prefixes."""
    out: List[Tuple[int, str]] = []
    heredoc = ""
    for lineno, line, info in _fenced(lines):
        if heredoc:
            if line.strip() == heredoc:
                heredoc = ""
            continue
        if info not in ("bash", "sh", "shell"):
            continue
        hd = _HEREDOC.search(line)
        m = _ASSIGN.match(line)
        if m:
            end = _value_end(m.group(2))
            rest = "" if end < 0 else m.group(2)[end:].strip()
            if not rest or rest.startswith(("#", ";", "&&", "||", "\\")):
                out.append((lineno, m.group(1)))
        if hd:
            heredoc = hd.group(1)
    return out


def _allowed_prefix(prefix: str, name: str) -> bool:
    """2-4 uppercase letters: a prefix of the hyphen-free name or the
    initials of its hyphen parts, plus an optional disambiguator
    (§7.2)."""
    if not re.fullmatch(r"[A-Z]{2,4}", prefix):
        return False
    parts = [p for p in name.upper().split("-") if p]
    joined = "".join(parts)
    bases = {joined[:k] for k in range(2, 5) if len(joined) >= k}
    initials = "".join(p[0] for p in parts)
    if len(initials) >= 2:
        bases.add(initials)
    return any(prefix.startswith(b) for b in bases)


@rule('WFL-7-1')
def rule_7_1_caller_state_prefix(
    lines: List[str],
    fields: dict,
) -> List[Finding]:
    """Caller-state variables in SKILL.md MUST use a 2-4 character
    prefix from the skill name (`sifu` -> `SIFU_`, `cr-review` ->
    `CR_`).

    Rule: WFL-7-1
    """
    name = fields.get("name", ("",))[0]
    if not name:
        return []
    findings: List[Finding] = []
    for ln, var in _standalone_assignments(lines):
        prefix = var.split("_", 1)[0] if "_" in var else ""
        if not _allowed_prefix(prefix, name):
            findings.append(
                ("SKILL.md", ln,
                 f"caller-state variable '{var}' lacks a 2-4 letter "
                 f"prefix from the skill name '{name}' — rename to "
                 f"<PREFIX>_{var.upper()}"))
    return findings


# ---------------------------------------------------------------------------
# Prompt templates (§6.2)
# ---------------------------------------------------------------------------

_LOOM_CMD = re.compile(r"output\s+(?:init|add)\b|runtime\s")
_JINJA = re.compile(r"\{\{.*?\}\}")
_SUBCMDS = {"output": ("init", "add"),
            "runtime": ("next", "complete", "fail", "reset", "status")}
# runtime subcommands taking `<workdir> <task_address>` positionally.
_POSITIONAL_TASK = ("complete", "fail", "reset")


def _commands(line: str) -> List[str]:
    """The shell text of ``line``: its inline code spans when it has
    any (prose around them is not a command), else the whole line."""
    spans = re.findall(r"`([^`]+)`", line)
    return spans if "`" in line else [line]


def _shell_words(line: str) -> List[str]:
    """Split ``line`` into words, keeping each ``{{ ... }}`` whole and
    dropping quotes."""
    jinja: List[str] = []

    def keep(m):
        jinja.append(m.group(0))
        return f"\x00{len(jinja) - 1}\x00"

    text = _JINJA.sub(keep, line)
    words = re.findall(r"\"[^\"]*\"|'[^']*'|\S+", text)
    out = []
    for w in words:
        if w[:1] in "'\"" and w[-1:] == w[:1] and len(w) > 1:
            w = w[1:-1]
        out.append(re.sub(r"\x00(\d+)\x00",
                          lambda m: jinja[int(m.group(1))], w))
    return out


def _resolve(word: str, assigns: dict) -> str:
    m = re.fullmatch(r"\$\{?([A-Za-z_]\w*)\}?", word)
    if m and m.group(1) in assigns:
        return assigns[m.group(1)]
    return word


def _meta_problem(value: str, meta: str, literal: "re.Pattern[str]") -> str:
    """Why ``value`` is not taken from ``input.<meta>``, or ''.
    Literals count only when they match ``literal`` (a path, an id);
    `$VAR` set outside the prompt and `<placeholder>` are undecidable."""
    if "{{" in value:
        return "" if f"input.{meta}" in value else f"not from input.{meta}"
    if literal.fullmatch(value):
        return f"literal '{value}' instead of input.{meta}"
    return ""


_LITERAL_PATH = re.compile(r"[~/]\S*")
_LITERAL_ID = re.compile(r"[a-z][a-z0-9{}/-]*")


def _loom_call_problems(words: List[str], assigns: dict) -> List[str]:
    """One message per loom call in ``words`` whose CLI, workdir or
    task address is not taken from the `input.__loom` / `__task`
    meta inputs."""
    out: List[str] = []
    for i in range(1, len(words) - 1):
        if words[i + 1] not in _SUBCMDS.get(words[i], ()):
            continue
        cli = _resolve(words[i - 1], assigns)
        if "{{" not in cli and "/" not in cli and "$" not in cli:
            continue  # prose mention such as `loom output add`
        sub = words[i + 1]
        args = words[i + 2:]
        problems = []
        p = _meta_problem(cli, "__loom.runtime", _LITERAL_PATH)
        if p:
            problems.append(f"CLI {p}")
        if args and not args[0].startswith("-"):
            p = _meta_problem(_resolve(args[0], assigns),
                              "__loom.workdir", _LITERAL_PATH)
            if p:
                problems.append(f"workdir {p}")
        task = ""
        if "--task" in args and args.index("--task") + 1 < len(args):
            task = args[args.index("--task") + 1]
        elif sub in _POSITIONAL_TASK and len(args) > 1:
            task = args[1]
        if task:
            p = _meta_problem(_resolve(task, assigns),
                              "__task.id", _LITERAL_ID)
            if p:
                problems.append(f"task address {p}")
        for p in problems:
            out.append(f"`{words[i]} {sub}` {p} — use "
                       f"{{{{ input.__loom.* }}}} / "
                       f"{{{{ input.__task.id }}}}")
    return out


@rule('WFL-6-2')
def rule_6_2_prompt_loom_meta(skill_dir: Path) -> List[Finding]:
    """Prompts MUST read the loom CLI and workdir from
    `input.__loom.runtime` / `input.__loom.workdir` and their own
    address from `input.__task.id`.

    The io.yaml declaration half (`__loom: {}` / `__task: {}`) is
    enforced by `loom validate` in rule_3_4_graphs_validate.

    Rule: WFL-6-2
    """
    findings: List[Finding] = []
    bodies = sorted(p for name in ("prompt.md.j2", "message.md.j2")
                    for p in skill_dir.glob(f"loom*/*/{name}"))
    for body in bodies:
        rel = str(body.relative_to(skill_dir))
        lines = body.read_text(encoding="utf-8").splitlines()
        if not any(_LOOM_CMD.search(ln) for ln in lines):
            continue
        assigns: dict = {}
        for ln in lines:
            m = _ASSIGN.match(ln)
            if m and m.group(1) not in assigns:
                words = _shell_words(m.group(2))
                assigns[m.group(1)] = words[0] if words else ""
        for lineno, ln in enumerate(lines, 1):
            for cmd in _commands(ln):
                findings.extend(
                    (rel, lineno, msg)
                    for msg in _loom_call_problems(
                        _shell_words(cmd), assigns))
    return findings
