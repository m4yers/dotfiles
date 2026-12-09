#!/usr/bin/env python3
"""Report over-long lines in steering and prompt markdown files.

Usage: lint-width.py FILE...

Limits follow the sifu style guide (references/style.md, STY-1-7): prose
lines wrap at 80 chars and table rows may extend to 100. Lines inside
fenced code blocks and single-line `name:`/`description:` frontmatter keys
are exempt.

Output: one "<file>:<line>: <length>" per violation on stdout. Exit 0 when
there are none, 1 when any line is over the limit, 2 when a file cannot be
read.
"""

import sys

PROSE_LIMIT = 80   # STY-1-7: prose wraps at 80 chars
TABLE_LIMIT = 100  # STY-1-7: tables may extend to 100 chars
EXEMPT_KEYS = ("name:", "description:")  # AUT-3-6: kept on one line


def lint(path):
    violations = []
    in_fence = False
    with open(path, encoding="utf-8") as f:
        for n, raw in enumerate(f, 1):
            line = raw.rstrip("\n")
            if line.lstrip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence or line.startswith(EXEMPT_KEYS):
                continue
            limit = TABLE_LIMIT if line.lstrip().startswith("|") else PROSE_LIMIT
            if len(line) > limit:
                violations.append((n, len(line)))
    return violations


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0 if len(sys.argv) >= 2 else 2)
    failed = False
    for path in sys.argv[1:]:
        try:
            found = lint(path)
        except (OSError, UnicodeDecodeError) as e:
            print("error: {}: {}".format(path, e), file=sys.stderr)
            sys.exit(2)
        for n, length in found:
            print("{}:{}: {}".format(path, n, length))
        failed = failed or bool(found)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
