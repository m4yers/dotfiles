#!/usr/bin/env python3
"""List installed skill namespaces, or check a new retro target path.

Default: print one name per line for every top-level directory (real or
symlink) under ~/.kiro/skills/. Exit 1 if ~/.kiro/skills/ does not exist.

--descriptions:
  Print "<name>\t<description>" per installed skill, from the `name:` and
  `description:` frontmatter lines of every SKILL.md under ~/.kiro/skills/
  (symlinks followed), sorted by name. Exit 1 if ~/.kiro/skills/ does not
  exist.

--check --area AREA [--location LOC] --name NAME:
  Resolve where a new skill, steering or prompt file would be written:
    skill     ~/.kiro/skills/LOC/NAME/
    steering  ~/.kiro/steering/LOC/NAME.md
    prompt    ~/.kiro/prompts/NAME.md   (flat; --location not allowed)
  LOC is required for skill and steering. Exit 1 with "error: ..." on
  stderr if the parent directory is missing, LOC or NAME is malformed, or
  the target path already exists. On success print the target path on
  stdout.
"""

import argparse
import locale
import os
import re
import sys
from pathlib import Path

KIRO = Path.home() / ".kiro"
SKILLS_DIR = KIRO / "skills"
AREA_ROOTS = {"skill": SKILLS_DIR, "steering": KIRO / "steering",
              "prompt": KIRO / "prompts"}
# Same character set as skill names (sifu authoring.md AUT-3-2).
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")


def fail(msg):
    print("error: {}".format(msg), file=sys.stderr)
    sys.exit(1)


def list_namespaces():
    if not SKILLS_DIR.is_dir():
        fail("{} does not exist".format(SKILLS_DIR))
    # is_dir() follows symlinks; hidden entries are skipped and names are
    # collated by locale, both like a shell glob.
    locale.setlocale(locale.LC_COLLATE, "")
    names = sorted((p.name for p in SKILLS_DIR.iterdir()
                    if not p.name.startswith(".") and p.is_dir()),
                   key=locale.strxfrm)
    for name in names:
        print(name)


def frontmatter_value(lines, key):
    for line in lines:
        if line.startswith(key + ":"):
            return line[len(key) + 1:].strip()
    return ""


def list_descriptions():
    if not SKILLS_DIR.is_dir():
        fail("{} does not exist".format(SKILLS_DIR))
    rows = []
    for dirpath, _dirs, files in os.walk(str(SKILLS_DIR), followlinks=True):
        if "SKILL.md" not in files or "/." in dirpath[len(str(SKILLS_DIR)):]:
            continue
        try:
            with open(os.path.join(dirpath, "SKILL.md"), encoding="utf-8") as f:
                lines = f.read().split("\n---", 1)[0].splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        name = frontmatter_value(lines, "name") or os.path.basename(dirpath)
        rows.append((name, frontmatter_value(lines, "description")))
    for name, description in sorted(rows):
        print("{}\t{}".format(name, description))


def check_target(area, location, name):
    if not NAME_RE.match(name):
        fail("bad name {!r}: use lowercase letters, digits, hyphens".format(name))
    if area == "prompt":
        parts = []
    else:
        parts = location.strip("/").split("/")
        if not location.strip("/") or any(not NAME_RE.match(p) for p in parts):
            fail("bad location {!r}: use slash-separated kebab names".format(location))
    parent = AREA_ROOTS[area].joinpath(*parts)
    if not parent.is_dir():
        fail("{} does not exist".format(parent))
    target = parent / name if area == "skill" else parent / (name + ".md")
    if target.exists() or target.is_symlink():
        fail("{} already exists; refusing to overwrite".format(target))
    print(target)


def main():
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("--check", action="store_true", help="check a target path")
    p.add_argument("--descriptions", action="store_true",
                   help="print name and description per installed skill")
    p.add_argument("--area", choices=sorted(AREA_ROOTS))
    p.add_argument("--location", help="namespace, e.g. home or aws/util")
    p.add_argument("--name", help="skill, steering or prompt name, no extension")
    args = p.parse_args()

    if args.descriptions:
        if args.check or args.area or args.location or args.name:
            p.error("--descriptions takes no other options")
        list_descriptions()
        return
    if not args.check:
        if args.area or args.location or args.name:
            p.error("--area/--location/--name require --check")
        list_namespaces()
        return
    if args.area == "prompt" and args.location:
        p.error("--area prompt is flat; omit --location")
    if not (args.area and args.name and (args.location or args.area == "prompt")):
        p.error("--check requires --area and --name, plus --location for "
                "skill and steering")
    check_target(args.area, args.location, args.name)


if __name__ == "__main__":
    main()
