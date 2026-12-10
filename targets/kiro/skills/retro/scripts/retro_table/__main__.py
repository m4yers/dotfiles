DOC = """Show, list, count, resolve, or delete pending retro items.

Items are grouped by target: one group per (area, target), and an item with
no target is a group of its own. Groups are ordered by their highest
severity, then area, then target; items within a group by severity, action,
then file name. The number N shown in the dashboard is the 1-based position
in that order; --list and --path use the same numbering. --delete takes the
stable item key (file stem) instead, so a stale number cannot delete the
wrong item. Code items are labeled <basename(root)>/<target>. Items whose
target is the retro skill, or code items whose root/target resolves inside
the retro skill dir, are flagged deferred, because the running flow does not
edit itself.

Modes (default: colored dashboard table):
  --list          JSON array on stdout, one object per item:
                    id        int   dashboard number N
                    key       str   stable item key (file stem)
                    group     int   dashboard group number G
                    path      str   absolute path of the JSON file
                    title     str
                    area      str   code|skill|steering|prompt ("unknown" if
                                    absent)
                    action    str   new|update ("?" if absent)
                    severity  str   high|medium|low
                    target    str|null
                    target_path str|null  resolved absolute root/target for
                                    code items; null otherwise
                    detail    str|null
                    evidence  str|null
                    root      str|null  project root the item was written in
                    session   str|null  session id the item was written in
                    deferred  bool  target is the retro skill itself
  --count         number of valid pending items on stdout; with
                  --min-severity S, only items of severity S or higher; with
                  --exclude-deferred, deferred items are not counted
  --path N        absolute path of item N on stdout
  --delete KEY... --decision D
                  delete items by key and append one JSON line per item
                  (decision, key, title, area, action, target, root) to
                  decisions.jsonl in the folder; prints
                  "deleted: <path>: <title>" per file; a deferred item is
                  refused (exit 2) unless --force-deferred is given
  --summary       print one line per decision from decisions.jsonl, e.g.
                  "Applied: skill/update sifu (title; title)", then remove
                  the log; prints "No decisions recorded." when empty; a
                  malformed log line is reported as an error, skipped, and
                  keeps the log and exits 1

A missing default folder counts as an empty queue; a missing --dir given
explicitly is an error.

Unreadable or malformed files are reported as "error: <file>: <reason>" on
stderr, skipped, and make the script exit 1 after the requested output.

The dashboard, notices, --summary, "deleted:" and "error:" lines are drawn
with rich; --list, --count and --path print plain values for parsing.
"""

import argparse
import json
import os
import sys
from pathlib import Path

from rich import box
from rich.console import Console
from rich.table import Table
from rich.text import Text

# Off a TTY rich defaults to 80 columns, which wraps titles in agent output.
NON_TTY_WIDTH = 120
out = Console(width=None if sys.stdout.isatty() else NON_TTY_WIDTH, highlight=False)
err = Console(stderr=True, width=None if sys.stderr.isatty() else NON_TTY_WIDTH,
              highlight=False)

DECISIONS = ("applied", "skipped", "covered")
DECISION_LOG = "decisions.jsonl"
DEFAULT_DIR = Path.home() / ".kiro" / "retro" / "pending"
SELF_TARGET = "retro"
# This file is scripts/retro_table/__main__.py; the skill dir is two up.
SKILL_DIR = os.path.realpath(os.path.join(os.path.dirname(os.path.realpath(__file__)),
                                          os.pardir, os.pardir))

# Sort order: high first, medium second, low third; 9 = unknown severity sorts last
SEVERITY_ORDER = {"high": 1, "medium": 2, "low": 3}
SEVERITY_STYLE = {
    "high": ("red", "●"),
    "medium": ("yellow", "◐"),
    "low": ("dim", "○"),
}
UNKNOWN_STYLE = ("", "?")


def error(message):
    err.print(Text(message, style="red"))


def normalize_target(target):
    if not target:
        return "—"
    parts = target.replace("~/.kiro/", "").rstrip("/").split("/")
    for drop in ("SKILL.md", "skills", "steering", "prompts", "dev", "diagnostics", "util"):
        while drop in parts:
            parts.remove(drop)
    name = "/".join(parts) if parts else os.path.basename(target)
    if name == "—":
        return name
    # Not str.removesuffix: this runs under the host python3, which is 3.7.
    return name[: -len(".md")] if name.endswith(".md") else name


def label(item):
    """Display and grouping label: <basename(root)>/<target> for code items."""
    if item["area"] == "code" and item.get("target"):
        root = item.get("root") or ""
        return "{}/{}".format(os.path.basename(root.rstrip("/")), item["target"])
    return normalize_target(item["target"])


def target_path(item):
    """Resolved absolute path of a code item's root/target, else None."""
    if item["area"] != "code" or not item["target"] or not item["root"]:
        return None
    return os.path.realpath(os.path.join(item["root"], item["target"]))


def is_deferred(item):
    if item["area"] == "code":
        path = target_path(item)
        if path is None:
            return False
        return path == SKILL_DIR or path.startswith(SKILL_DIR + os.sep)
    return (item["area"] == "skill" and
            normalize_target(item["target"]).split("/")[-1] == SELF_TARGET)


def load_items(pending):
    """Return (items, had_errors); items are sorted dicts with an id."""
    items = []
    had_errors = False
    for f in sorted(pending.glob("*.json")):
        try:
            d = json.loads(f.read_text())
            item = {
                "key": f.stem,
                "path": str(f.resolve()),
                "title": d["title"],
                "area": d.get("area", "unknown"),
                "action": d.get("action", "?"),
                "severity": d["severity"],
                "target": d.get("target"),
                "detail": d.get("detail"),
                "evidence": d.get("evidence"),
                "root": d.get("root"),
                "session": d.get("session"),
            }
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
            # ValueError covers json.JSONDecodeError and bad UTF-8.
            reason = "missing key {}".format(e) if isinstance(e, KeyError) else e
            error("error: {}: {}".format(f, reason))
            had_errors = True
            continue
        item["target_path"] = target_path(item)
        item["deferred"] = is_deferred(item)
        items.append(item)
    return group_items(items), had_errors


def severity_rank(item):
    return SEVERITY_ORDER.get(item["severity"], 9)


def group_items(items):
    """Group items by (area, target), order the groups, and number both."""
    groups = {}
    for item in items:
        target = label(item)
        key = (item["area"], target if target != "—" else item["path"])
        groups.setdefault(key, []).append(item)
    for members in groups.values():
        members.sort(key=lambda r: (severity_rank(r), r["action"], r["path"]))
    ordered = sorted(
        groups.values(),
        key=lambda m: (min(severity_rank(r) for r in m), m[0]["area"], label(m[0])),
    )
    result = []
    for g, members in enumerate(ordered, 1):
        for item in members:
            item["group"] = g
            item["id"] = len(result) + 1
            result.append(item)
    return result


def pick(items, n):
    if n < 1 or n > len(items):
        error("error: no item #{} (have {})".format(n, len(items)))
        sys.exit(2)
    return items[n - 1]


def delete(items, keys, decision, pending, force_deferred=False):
    root = pending.resolve()
    by_key = {item["key"]: item for item in items}
    chosen = []
    for key in dict.fromkeys(keys):
        if key not in by_key:
            error("error: no item with key {}".format(key))
            sys.exit(2)
        if by_key[key]["deferred"] and not force_deferred:
            error("error: {}: deferred (targets the retro skill); "
                  "pass --force-deferred to delete it".format(key))
            sys.exit(2)
        chosen.append(by_key[key])
    for item in chosen:
        path = Path(item["path"])
        # Refuse anything that resolves outside the pending dir.
        if path.parent != root or path.suffix != ".json":
            error("error: {}: not inside {}".format(path, root))
            sys.exit(2)
    with open(root / DECISION_LOG, "a") as log:
        for item in chosen:
            fields = ("key", "title", "area", "action", "target", "root")
            entry = dict({"decision": decision}, **{k: item[k] for k in fields})
            log.write(json.dumps(entry, ensure_ascii=False) + "\n")
    for item in chosen:
        os.remove(item["path"])
        out.print(Text("deleted: {}: {}".format(item["path"], item["title"])))


def summary(pending):
    log = pending / DECISION_LOG
    if not log.exists():
        out.print("No decisions recorded.", style="dim")
        return
    groups = {}
    had_errors = False
    for n, line in enumerate(log.read_text().splitlines(), 1):
        if not line.strip():
            continue
        try:
            e = json.loads(line)
            name = "{}/{} {}".format(e["area"], e["action"], label(e))
            groups.setdefault(e["decision"], {}).setdefault(name, []).append(e["title"])
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            reason = "missing key {}".format(exc) if isinstance(exc, KeyError) else exc
            error("error: {}:{}: {}".format(DECISION_LOG, n, reason))
            had_errors = True
    for decision in DECISIONS:
        if decision in groups:
            parts = ["{} ({})".format(name, "; ".join(titles))
                     for name, titles in groups[decision].items()]
            line = Text.assemble((decision.capitalize() + ":", "bold"), " ", ", ".join(parts))
            out.print(line)
    if had_errors:
        # Keep the log so the bad lines can be inspected.
        sys.exit(1)
    log.unlink()


def print_table(items):
    if not items:
        out.print("No pending retro items.", style="dim")
        return
    table = Table(box=box.SIMPLE_HEAD, header_style="bold", pad_edge=False)
    table.add_column("#", no_wrap=True)
    table.add_column("", no_wrap=True)
    table.add_column("Area", no_wrap=True)
    table.add_column("Action", no_wrap=True)
    table.add_column("Target", no_wrap=True)
    table.add_column("Finding", overflow="fold")
    group = None
    for item in items:
        if item["group"] != group:
            if group is not None:
                table.add_section()
            group = item["group"]
            members = [r for r in items if r["group"] == group]
            gstyle, _ = SEVERITY_STYLE.get(min(members, key=severity_rank)["severity"],
                                           UNKNOWN_STYLE)
            table.add_row(
                Text("G{}".format(group)), "", Text(item["area"]), "",
                Text(label(item)),
                Text("({} items)".format(len(members))),
                style="bold " + gstyle,
            )
        style, icon = SEVERITY_STYLE.get(item["severity"], UNKNOWN_STYLE)
        finding = item["title"] + (" [deferred: edits retro]" if item["deferred"] else "")
        table.add_row(
            Text(str(item["id"])), icon, Text(item["area"]), Text(item["action"]),
            Text(label(item)), Text(finding), style=style,
        )
    out.print(table)
    if any(item["deferred"] for item in items):
        out.print("Deferred items target the retro skill; apply them outside a retro.",
                  style="yellow")


def main():
    parser = argparse.ArgumentParser(
        description=DOC, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--dir",
        default=None,
        type=Path,
        help="Path to retro pending directory",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--list", action="store_true", help="print items as JSON")
    mode.add_argument("--count", action="store_true", help="print item count")
    mode.add_argument("--path", type=int, metavar="N", help="print path of item N")
    mode.add_argument(
        "--delete", nargs="+", metavar="KEY", help="delete items by key"
    )
    mode.add_argument("--summary", action="store_true", help="print decisions")
    parser.add_argument("--decision", choices=DECISIONS, help="decision for --delete")
    parser.add_argument("--exclude-deferred", action="store_true",
                        help="with --count, skip deferred items")
    parser.add_argument("--force-deferred", action="store_true",
                        help="with --delete, allow deleting deferred items")
    parser.add_argument("--min-severity", choices=tuple(SEVERITY_ORDER),
                        help="with --count, count only this severity or higher")
    args = parser.parse_args()
    if args.delete and not args.decision:
        parser.error("--delete requires --decision")

    explicit = args.dir is not None
    args.dir = args.dir if explicit else DEFAULT_DIR
    # A never-created default folder is an empty queue; glob() yields nothing.
    if (explicit or args.dir.exists()) and not args.dir.is_dir():
        error("error: {}: not a directory".format(args.dir))
        sys.exit(1)

    items, had_errors = load_items(args.dir)
    if args.list:
        order = ("id", "key", "group", "path", "title", "area", "action", "severity",
                 "target", "target_path", "detail", "evidence", "root", "session", "deferred")
        print(json.dumps([{k: it[k] for k in order} for it in items], indent=2,
                         ensure_ascii=False))
    elif args.count:
        limit = SEVERITY_ORDER[args.min_severity] if args.min_severity else 9
        print(sum(1 for it in items if severity_rank(it) <= limit
                  and not (args.exclude_deferred and it["deferred"])))
    elif args.path is not None:
        print(pick(items, args.path)["path"])
    elif args.delete:
        delete(items, args.delete, args.decision, args.dir, args.force_deferred)
    elif args.summary:
        summary(args.dir)
    else:
        print_table(items)

    if had_errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
