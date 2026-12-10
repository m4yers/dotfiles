#!/usr/bin/env python3
"""Print the retro count line for the pending folder.

Usage:
  retro_status.py [--session ID] [--dir DIR]

Arguments:
  --session  Session id; defaults to the KIRO_SESSION_ID environment
             variable. A usage error when both are missing.
  --dir      Pending directory (default: ~/.kiro/retro/pending/)

Output:
  "🌱 retro: N pending", plus " · K this session" when K > 0, where N is the
  number of *.json files in DIR and K the number of those whose `session`
  equals the session id. Unreadable item files count toward N but not K.
  Prints nothing when N = 0.
"""
import argparse
import glob
import json
import os

DEFAULT_DIR = os.path.join(os.path.expanduser("~"), ".kiro", "retro", "pending")
SESSION_ENV = "KIRO_SESSION_ID"


def default_session():
    return os.environ.get(SESSION_ENV)


def format_line(pending, session):
    files = glob.glob(os.path.join(pending, "*.json"))
    if not files:
        return ""
    mine = 0
    for path in files:
        try:
            with open(path, encoding="utf-8") as f:
                if json.load(f).get("session") == session:
                    mine += 1
        except (OSError, ValueError, AttributeError):
            continue
    line = "🌱 retro: {} pending".format(len(files))
    return line + (" · {} this session".format(mine) if mine else "")


def main():
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("--session", default=default_session())
    p.add_argument("--dir", default=DEFAULT_DIR)
    args = p.parse_args()
    if not args.session:
        p.error("--session is required when {} is unset".format(SESSION_ENV))
    line = format_line(args.dir, args.session)
    if line:
        print(line)


if __name__ == "__main__":
    main()
