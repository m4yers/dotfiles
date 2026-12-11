#!/usr/bin/env python3
"""Discover and validate mjolnir playbooks and principle skills.

Walks ~/.kiro/skills (following symlinks) for:
  playbooks   */mjolnir/playbooks/*.md
  principles  */principle-*/SKILL.md

Playbook frontmatter keys:
  name        required
  when        required, routing condition
  route       playbook | skill (default playbook)
  target      skill name, required when route is skill
  overrides   core, lets an extension playbook replace a core one

A playbook's principles are the `principle-<name>` skills its body cites.

Commands:
  list [--json]     playbook table and principle index
  path <playbook>   print the playbook's file path

`list --json` prints:
  {"playbooks": [{"name", "when", "route", "target", "principles",
                  "overrides", "namespace", "path"}],
   "principles": [{"name", "description", "path"}]}

Exit 1 on validation errors (message names file and key); missing
principle skills are warnings on stderr and keep exit 0.
"""

import argparse
import json
import os
import re
import sys

SKILLS_ROOT = os.path.expanduser("~/.kiro/skills")
CORE_NAMESPACE = "home"
ROUTES = ("playbook", "skill")
PLAYBOOK_RE = re.compile(r"(?:^|/)mjolnir/playbooks/[^/]+\.md$")
PRINCIPLE_RE = re.compile(r"(?:^|/)principle-[^/]+/SKILL\.md$")
PRINCIPLE_REF_RE = re.compile(r"\bprinciple-([a-z0-9]+(?:-[a-z0-9]+)*)")


def read_frontmatter(path, errors=None):
    """Return the single-line `key: value` frontmatter of a markdown file.

    When `errors` is a list, append a message for each key with an empty
    value or an indented continuation line (block lists are not parsed).
    """
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    meta = {}
    if not lines or lines[0].strip() != "---":
        return meta
    key = ""
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if errors is not None and line[:1].isspace() and line.strip():
            errors.append(f"{path}: key '{key.strip()}' has a continuation "
                          "line; use a single-line value or inline [a, b] "
                          "list")
            continue
        key, sep, value = line.partition(":")
        if not sep:
            continue
        value = value.strip()
        if errors is not None and not value:
            errors.append(f"{path}: key '{key.strip()}' is empty; "
                          "use a single-line value or inline [a, b] list")
        if value.startswith("[") and value.endswith("]"):
            meta[key.strip()] = [v.strip().strip("'\"")
                                 for v in value[1:-1].split(",") if v.strip()]
        else:
            meta[key.strip()] = value.strip("'\"")
    return meta


def walk_files():
    """Yield paths relative to SKILLS_ROOT, once per real file."""
    seen_dirs, seen_files = set(), set()
    for dirpath, dirnames, filenames in os.walk(SKILLS_ROOT, followlinks=True):
        real = os.path.realpath(dirpath)
        if real in seen_dirs:
            dirnames[:] = []
            continue
        seen_dirs.add(real)
        dirnames[:] = sorted(d for d in dirnames
                             if not d.startswith(".") and d != "__pycache__")
        for name in sorted(filenames):
            full = os.path.join(dirpath, name)
            if os.path.realpath(full) in seen_files:
                continue
            seen_files.add(os.path.realpath(full))
            yield os.path.relpath(full, SKILLS_ROOT)


def namespace_of(rel):
    return rel.split("/mjolnir/")[0] if "/mjolnir/" in rel else ""


def discover():
    """Return (playbooks, principles, errors, warnings)."""
    playbook_files, principles = [], []
    for rel in walk_files():
        if PLAYBOOK_RE.search(rel):
            playbook_files.append(rel)
        elif PRINCIPLE_RE.search(rel):
            meta = read_frontmatter(os.path.join(SKILLS_ROOT, rel))
            principles.append({
                "name": meta.get("name") or rel.split("/")[-2],
                "description": meta.get("description", ""),
                "path": os.path.join(SKILLS_ROOT, rel),
            })
    # Core first, so a later extension playbook is the one that overrides.
    playbook_files.sort(key=lambda r: (namespace_of(r) != CORE_NAMESPACE, r))

    errors, warnings, playbooks = [], [], {}
    principle_names = {p["name"] for p in principles}
    for rel in playbook_files:
        path = os.path.join(SKILLS_ROOT, rel)
        file_errors = []
        meta = read_frontmatter(path, file_errors)
        for key in ("name", "when"):
            if not meta.get(key):
                file_errors.append(f"{path}: missing key '{key}'")
        route = meta.get("route", "playbook")
        if route not in ROUTES:
            file_errors.append(f"{path}: key 'route' is '{route}', "
                               f"expected one of {', '.join(ROUTES)}")
        if route == "skill" and not meta.get("target"):
            file_errors.append(f"{path}: key 'target' is required "
                               "when route is skill")
        with open(path, encoding="utf-8") as f:
            principles_list = sorted(set(PRINCIPLE_REF_RE.findall(f.read())))
        name = meta.get("name", "")
        if name in playbooks and meta.get("overrides") != "core":
            file_errors.append(
                f"{path}: key 'name' duplicates playbook '{name}' from "
                f"{playbooks[name]['path']}; set 'overrides: core' to replace it")
        errors.extend(file_errors)
        if file_errors:
            continue
        for p in principles_list:
            if f"principle-{p}" not in principle_names:
                warnings.append(f"{path}: principle '{p}' has no "
                                f"principle-{p} skill")
        playbooks[name] = {
            "name": name,
            "when": meta["when"],
            "route": route,
            "target": meta.get("target", ""),
            "principles": principles_list,
            "overrides": meta.get("overrides", ""),
            "namespace": namespace_of(rel),
            "path": path,
        }
    return list(playbooks.values()), principles, errors, warnings


def print_markdown(playbooks, principles):
    print("## Playbooks\n")
    print("| Name | When | Route | Source |")
    print("| ---- | ---- | ----- | ------ |")
    for p in playbooks:
        route = p["route"] + (f" ({p['target']})" if p["target"] else "")
        print(f"| {p['name']} | {p['when']} | {route} | {p['namespace']} |")
    print("\n## Principles\n")
    if not principles:
        print("(no principle-* skills found)")
        return
    print("| Name | Description |")
    print("| ---- | ----------- |")
    for p in principles:
        print(f"| {p['name']} | {p['description']} |")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    list_cmd = sub.add_parser("list", help="playbook table and principle index")
    list_cmd.add_argument("--json", action="store_true", help="machine output")
    path_cmd = sub.add_parser("path", help="print a playbook's file path")
    path_cmd.add_argument("playbook")
    args = parser.parse_args()

    playbooks, principles, errors, warnings = discover()
    for w in warnings:
        print(f"warning: {w}", file=sys.stderr)
    if errors:
        for e in errors:
            print(f"error: {e}", file=sys.stderr)
        return 1

    if args.command == "list":
        if args.json:
            print(json.dumps({"playbooks": playbooks, "principles": principles},
                             indent=2))
        else:
            print_markdown(playbooks, principles)
        return 0

    for p in playbooks:
        if p["name"] == args.playbook:
            print(p["path"])
            return 0
    names = ", ".join(p["name"] for p in playbooks)
    print(f"error: no playbook '{args.playbook}'; known: {names}",
          file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
