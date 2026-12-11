#!/usr/bin/env python3
"""Markdown checkbox todo list, one file per path.

File format (owned by this script; any other line fails every command
except delete with 'line N: unexpected content'):

    # <title>

    - [x] crossed item
      > comment
    - [-] ~~struck item~~
      > comment
    - [ ] current item
    - [ ] later item

Blank lines are allowed; a write keeps only the one after the title.
The current item is the first `- [ ]` item.

Commands:

    help                     print this text
    create <path> <title>    write '# <title>'; fail if the file exists
    delete <path>            remove the file
    next <path>              print the current item text
    append <path> <text>     add an open item at the end
    insert <path> <text>     add an open item before the current one
    cross <path> <comment>   mark the current item [x], add '  > <comment>'
    strike <path> <comment>  mark it [-] ~~text~~, add '  > <comment>'

Exit codes: 0 ok, 1 no current item (next, cross, strike), 2 any other
error (missing file, file exists, bad format, bad argument). Errors go
to stderr.

Tests: test_todo.py next to this script.
"""
import argparse
import os
import re
import shutil
import sys
import tempfile
from dataclasses import dataclass, field
from typing import List

TITLE = re.compile(r"^# (.+)$")
ITEM = re.compile(r"^- \[( |x|-)\] (.*)$")
COMMENT = re.compile(r"^  > ?(.*)$")

OPEN, CROSSED, STRUCK = " ", "x", "-"

# Exit codes are part of the API (see the docstring); 2 also matches argparse.
EXIT_NO_CURRENT = 1
EXIT_ERROR = 2


class TodoError(Exception):
    def __init__(self, message, code=EXIT_ERROR):
        super().__init__(message)
        self.code = code


@dataclass
class Item:
    state: str
    text: str
    comments: List[str] = field(default_factory=list)


def one_line(value, what):
    if value.splitlines() != [value] or not value.strip():
        raise TodoError("{} must be one non-empty line".format(what))
    return value


def load(path):
    with open(path) as f:
        lines = f.read().splitlines()
    title = TITLE.match(lines[0]) if lines else None
    if not title:
        raise TodoError("{}: line 1: expected '# <title>'".format(path))
    items = []
    for n, line in enumerate(lines[1:], start=2):
        item = ITEM.match(line)
        comment = COMMENT.match(line)
        if not line.strip():
            continue
        if item:
            items.append(Item(item.group(1), item.group(2)))
        elif comment and items:
            items[-1].comments.append(comment.group(1))
        else:
            raise TodoError(
                "{}: line {}: unexpected content: {}".format(path, n, line))
    return title.group(1), items


def dump(title, items):
    out = ["# " + title, ""]
    for item in items:
        out.append("- [{}] {}".format(item.state, item.text))
        out.extend("  > " + c if c else "  >" for c in item.comments)
    return "\n".join(out) + "\n"


def save(path, title, items):
    fd, tmp = tempfile.mkstemp(
        dir=os.path.dirname(os.path.abspath(path)), prefix=".todo-")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(dump(title, items))
        shutil.copymode(path, tmp)
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise


def current(path, items):
    for i, item in enumerate(items):
        if item.state == OPEN:
            return i
    raise TodoError("{}: no current item".format(path), EXIT_NO_CURRENT)


def cmd_help():
    print(__doc__.strip())


def cmd_create(path, title):
    one_line(title, "title")
    try:
        with open(path, "x") as f:
            f.write(dump(title, []))
    except FileExistsError:
        raise TodoError("{}: already exists".format(path))


def cmd_delete(path):
    os.remove(path)


def cmd_next(path):
    _, items = load(path)
    print(items[current(path, items)].text)


def cmd_append(path, text):
    one_line(text, "text")
    title, items = load(path)
    items.append(Item(OPEN, text))
    save(path, title, items)


def cmd_insert(path, text):
    one_line(text, "text")
    title, items = load(path)
    try:
        at = current(path, items)
    except TodoError:
        at = len(items)
    items.insert(at, Item(OPEN, text))
    save(path, title, items)


def close_current(path, comment, state):
    if not comment.strip():
        raise TodoError("comment must have a non-blank line")
    title, items = load(path)
    item = items[current(path, items)]
    item.state = state
    if state == STRUCK:
        item.text = "~~{}~~".format(item.text)
    item.comments.extend(comment.splitlines())
    save(path, title, items)


def cmd_cross(path, comment):
    close_current(path, comment, CROSSED)


def cmd_strike(path, comment):
    close_current(path, comment, STRUCK)


COMMANDS = {
    "help": ((), "print commands, file format and exit codes", cmd_help),
    "create": (("path", "title"), "write '# <title>'; fail if it exists",
               cmd_create),
    "delete": (("path",), "remove the file", cmd_delete),
    "next": (("path",), "print the current item text", cmd_next),
    "append": (("path", "text"), "add an open item at the end", cmd_append),
    "insert": (("path", "text"), "add an open item before the current one",
               cmd_insert),
    "cross": (("path", "comment"), "mark the current item done", cmd_cross),
    "strike": (("path", "comment"), "mark the current item skipped",
               cmd_strike),
}


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="todo", description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", metavar="command")
    sub.required = True
    for name, (names, help_text, _) in COMMANDS.items():
        cmd = sub.add_parser(name, help=help_text)
        for arg in names:
            cmd.add_argument(arg)
    args = vars(parser.parse_args(argv))
    func = COMMANDS[args.pop("command")][2]
    try:
        func(**args)
    except TodoError as e:
        print("todo: {}".format(e), file=sys.stderr)
        return e.code
    except OSError as e:
        print("todo: {}: {}".format(e.filename, e.strerror), file=sys.stderr)
        return EXIT_ERROR
    return 0


if __name__ == "__main__":
    sys.exit(main())
