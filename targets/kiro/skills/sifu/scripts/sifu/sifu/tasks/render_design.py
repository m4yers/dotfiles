"""Tool task: render the `design-author` output as a review card.

The design-review gate shows this card instead of the design YAML. It
stays at the logical level and fits one terminal screen: what the skill
is, how it works (a hop chain, or a top-down stage view of the loomv2
tasks for workflows), its commands, key behaviours, files and
decisions, one line each. Long section and file outlines stay in the
design YAML, where skill-materialize reads them.

The card is plain fixed-width text so it reads the same in vim, `less`
or `cat`. It is read-only presentation; edits go through revise.
"""
from __future__ import annotations

import re
import textwrap

# Card width: two columns under the 80-char authoring ceiling (§5.7) so
# the editor pane never wraps a line.
WIDTH = 78
# Name column of the stage view; longer task ids push the label right.
_TASK_COL = 24
_GLYPH = {"tool": "○", "agent": "◆", "human": "▣", "subgraph": "◫"}
_LEGEND = "○ tool  ◆ agent  ▣ you  ◫ subgraph  ? conditional  ┐┘ loop"
# `loom/<task>/` or `loom-<name>/<task>/` task folder paths.
_TASK_FOLDER = re.compile(r"^(loom[a-z0-9-]*)/[a-z][a-z0-9-]*/")


def _render(design: dict) -> str:
    """Return the review card for one design payload."""
    fm = design.get("frontmatter") or {}
    out = _header(fm, design)
    tasks = design.get("tasks") or []
    if tasks:
        out += _section("FLOW", _flow_stages(tasks))
    else:
        out += _section("HOW IT WORKS", _flow_chain(design.get("flow")))
    out += _section("COMMANDS", _commands(design.get("cli_surface")))
    out += _section("BEHAVIOUR", [
        line for b in design.get("behaviour") or []
        for line in textwrap.wrap(b, WIDTH, initial_indent="  • ",
                                  subsequent_indent="    ")])
    out += _section("FILES", _files(fm, design))
    out += _section("DECISIONS", _two_columns(
        [(d.get("choice", ""), d.get("because", ""))
         for d in design.get("decisions") or []]))
    out += ["", "─" * WIDTH,
            "details: the design YAML next to this card (section and file "
            "outlines)", ""]
    return "\n".join(out)


def _header(fm: dict, design: dict) -> list[str]:
    name = fm.get("name", "<unnamed>")
    kind = fm.get("type", "<no-type>")
    count = f"{len(design.get('files') or []) + 1} files"
    purpose, _, use = (fm.get("description") or "").partition("Use when")
    out = [f"{name}  ·  {kind}".ljust(WIDTH - len(count)) + count,
           "─" * WIDTH]
    out += textwrap.wrap(purpose.strip(), WIDTH)
    triggers = re.findall(r'"([^"]+)"', use)
    if triggers:
        out += textwrap.wrap("triggers: " + " · ".join(triggers), WIDTH,
                             subsequent_indent="          ")
    return out


def _section(title: str, body: list[str]) -> list[str]:
    return ["", title, *body] if body else []


def _flow_chain(edges) -> list[str]:
    """`from`, then one `│ label` / `▼ to` pair per hop."""
    if not edges:
        return []
    out = [f"  {edges[0].get('from', '')}"]
    for e in edges:
        out += [f"    │ {e.get('label', '')}", f"    ▼ {e.get('to', '')}"]
    return out


def _commands(cli) -> list[str]:
    if not cli:
        return []
    w = max(len(c.get("command", "")) for c in cli)
    rows = [(f"{c.get('command', ''):<{w}}  {c.get('args', '')}".rstrip(),
             c.get("description", "")) for c in cli]
    return _two_columns(rows)


def _two_columns(rows: list[tuple[str, str]], indent: int = 2) -> list[str]:
    """Left column padded to its widest cell; the right one wraps under
    itself."""
    if not rows:
        return []
    w = max(len(a) for a, _ in rows)
    pad = " " * indent
    out = []
    for a, b in rows:
        parts = textwrap.wrap(b, WIDTH - indent - w - 2) or [""]
        out.append(f"{pad}{a:<{w}}  {parts[0]}".rstrip())
        out += [f"{pad}{'':<{w}}  {p}" for p in parts[1:]]
    return out


def _depths(tasks: list[dict]) -> dict[str, int]:
    """Longest dependency path to each task; entry tasks are 0."""
    deps = {t["id"]: [d for d in t.get("depends_on") or []] for t in tasks}
    memo: dict[str, int] = {}

    def depth(tid: str, trail: frozenset) -> int:
        if tid not in memo:
            memo[tid] = 1 + max((depth(d, trail | {tid}) for d in deps[tid]
                                 if d in deps and d not in trail),
                                default=-1)
        return memo[tid]

    for t in tasks:
        depth(t["id"], frozenset())
    return memo


def _flow_stages(tasks: list[dict]) -> list[str]:
    """One line per task, top-down by dependency depth. Tasks of one
    stage group with ┌├└; a rail marks each loop from header to latch;
    fan-outs sharing a `ref` collapse to `<ref> ×N`."""
    depth = _depths(tasks)
    headers = {t["latch"]["header"]: t["latch"] for t in tasks
               if t.get("latch")}
    latches = {t["id"] for t in tasks if t.get("latch")}
    stages: dict[int, list[dict]] = {}
    for t in tasks:
        stages.setdefault(depth[t["id"]], []).append(t)
    out, inside = [], False
    for n in sorted(stages):
        cells = []
        for group in _group_by_ref(stages[n]):
            t = group[0]
            name = (f"{t['ref']} ×{len(group)}" if len(group) > 1
                    else t["id"]) + ("?" if t.get("when") else "")
            cells.append((t, name))
        for i, (t, name) in enumerate(cells):
            tree = " " if len(cells) == 1 else (
                "┌" if i == 0 else "└" if i == len(cells) - 1 else "├")
            note = ""
            if t["id"] in headers:
                rail, inside = "┐", True
                note = f"   ↻ ≤{headers[t['id']].get('fuel', '?')}×"
            elif t["id"] in latches:
                rail, inside = "┘", False
            else:
                rail = "│" if inside else " "
            glyph = _GLYPH.get(t.get("kind", ""), "·")
            out.append(f"  {tree} {glyph} {name:<{_TASK_COL}} {rail} "
                       f"{t.get('label', '')}{note}".rstrip())
    gates = [t["id"] for t in tasks if t.get("kind") == "human"]
    out.append("")
    if gates:
        out += textwrap.wrap(f"you are asked {len(gates)}×: "
                             + ", ".join(gates), WIDTH,
                             initial_indent="  ", subsequent_indent="    ")
    out.append(f"  {_LEGEND}")
    return out


def _files(fm: dict, design: dict) -> list[str]:
    """SKILL.md plus every non-task file; task folders collapse to one
    row per loom root (the FLOW section names the tasks)."""
    sections = [s.get("heading", "") for s in design.get("sections") or []
                if s.get("heading") != fm.get("name")]
    rows = [("SKILL.md", " · ".join(sections) if sections
             else "template sections")]
    folders: dict[str, set] = {}
    for f in design.get("files") or []:
        path = (f.get("path") or "").strip()
        m = _TASK_FOLDER.match(path)
        if m:
            folders.setdefault(m.group(1), set()).add(path.split("/")[1])
            continue
        rows.append((path, (f.get("purpose") or "").strip()))
    rows += [(f"{root}/<task>/", f"{len(names)} task folders")
             for root, names in sorted(folders.items())]
    return _two_columns(rows)


def _group_by_ref(tasks: list[dict]) -> list[list[dict]]:
    """Group consecutive tasks that share a non-empty `ref` (instances
    of one task folder). Tasks without `ref` form singleton groups."""
    groups: list[list[dict]] = []
    for t in tasks:
        ref = (t.get("ref") or "").strip()
        if (groups and ref
                and (groups[-1][0].get("ref") or "").strip() == ref):
            groups[-1].append(t)
        else:
            groups.append([t])
    return groups
