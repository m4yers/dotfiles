#!/usr/bin/env python3
"""Write a retro JSON file to a target directory.

Usage:
  write-retro-item.py --dir DIR --area AREA --action ACTION \
    --severity SEVERITY --title TITLE --detail DETAIL \
    --evidence EVIDENCE [--target TARGET] [--session ID]

Arguments:
  --dir        Directory to write the JSON file into
  --area       code|skill|steering|prompt
  --action     new|update
  --severity   high|medium|low
  --title      Short description
  --detail     What happened and what should change
  --evidence   Relevant conversation context
  --target     Short name for the target; for code, a path relative to
               the project root (required for --area code)
  --session    Session id; defaults to the KIRO_SESSION_ID environment
               variable. A usage error when both are missing.

Output:
  Writes DIR/<YYYYmmdd-HHMMSS-ffffff>.json, a JSON object with these keys:
    area      str       code|skill|steering|prompt
    action    str       new|update
    severity  str       high|medium|low
    target    str|null  value of --target, null when omitted
    title     str       value of --title
    detail    str       value of --detail
    evidence  str       value of --evidence
    session   str       value of --session or KIRO_SESSION_ID
    root      str       absolute project root: `git rev-parse
                        --show-toplevel` in the cwd, else the cwd
  Prints labeled lines on stdout:
    key: <YYYYmmdd-HHMMSS-ffffff>   the item key; pass it to
                                    retro-table.sh --delete
    path: <written file path>
  then the count line from retro_status.py (none when the folder is empty).
"""
import argparse
import json
import os
import subprocess
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import retro_status  # noqa: E402

AREAS = {"code", "skill", "steering", "prompt"}
ACTIONS = {"new", "update"}
SEVERITIES = {"high", "medium", "low"}


def project_root():
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            universal_newlines=True,
        )
    except OSError:
        return os.getcwd()
    root = out.stdout.strip()
    return root if out.returncode == 0 and root else os.getcwd()


def main():
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("--dir", required=True, help="Target directory")
    p.add_argument("--area", required=True, choices=sorted(AREAS))
    p.add_argument("--action", required=True, choices=sorted(ACTIONS))
    p.add_argument("--severity", required=True, choices=sorted(SEVERITIES))
    p.add_argument("--title", required=True)
    p.add_argument("--detail", required=True)
    p.add_argument("--evidence", required=True)
    p.add_argument("--target", default=None)
    p.add_argument("--session", default=retro_status.default_session())
    args = p.parse_args()
    if not args.session:
        p.error("--session is required when {} is unset".format(
            retro_status.SESSION_ENV))
    if args.area == "code" and not args.target:
        p.error("--target is required for --area code")

    os.makedirs(args.dir, exist_ok=True)

    ts = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    path = os.path.join(args.dir, f"{ts}.json")

    item = {
        "area": args.area,
        "action": args.action,
        "severity": args.severity,
        "target": args.target,
        "title": args.title,
        "detail": args.detail,
        "evidence": args.evidence,
        "session": args.session,
        "root": project_root(),
    }

    with open(path, "w") as f:
        json.dump(item, f, indent=2)
        f.write("\n")

    print("key: {}".format(ts))
    print("path: {}".format(path))
    try:
        line = retro_status.format_line(args.dir, args.session)
    except OSError as e:
        print("warning: count failed: {}".format(e), file=sys.stderr)
        return
    if line:
        print(line)


if __name__ == "__main__":
    main()
