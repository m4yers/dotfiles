#!/usr/bin/env python3
"""Per-session mjolnir plan checklist and decision log.

State lives in ~/.kiro-mjolnir/<session>/, where session is
$KIRO_SESSION_ID, else a timestamp chosen on init (later commands
without $KIRO_SESSION_ID use the newest session dir holding a plan.md
and print its path to stderr).

plan.md     markdown checklist, one `- [s] N. <step>` line per step,
            s = ' ' open, 'x' checked, '-' skipped, '~' superseded;
            an indented `- evidence|skipped|superseded: ...` note
            follows a closed step.
decisions.tsv  columns: time, step, choice, why, reversible

Commands: init, show, check, skip, add, reroute, decide, decisions,
status, brief. `check`/`skip` reject a blank --evidence/--reason.
`status` exits 0 when every step is closed with a non-empty note, else 1
and lists the rest. `brief` prints a sub-agent prompt scaffold whose
first line points at references/worker.md.
"""

import argparse
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from realms import read_frontmatter  # noqa: E402

STATE_ROOT = os.path.expanduser("~/.kiro-mjolnir")
REALMS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "realms.py")
WORKER = os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "references", "worker.md")
STEP_RE = re.compile(r"^- \[(.)\] (\d+)\. (.*)$")
NOTE_RE = re.compile(r"^\s+- (evidence|skipped|superseded): ")
DECISION_COLUMNS = ["time", "step", "choice", "why", "reversible"]


class PlanError(Exception):
    pass


def session_dir(create=False):
    session = os.environ.get("KIRO_SESSION_ID")
    if session:
        return os.path.join(STATE_ROOT, session)
    if create:
        session = time.strftime("%Y%m%d-%H%M%S")
        print(f"session: {session} (KIRO_SESSION_ID unset)", file=sys.stderr)
        return os.path.join(STATE_ROOT, session)
    dirs = [os.path.join(STATE_ROOT, d) for d in os.listdir(STATE_ROOT)] \
        if os.path.isdir(STATE_ROOT) else []
    dirs = [d for d in dirs if os.path.isfile(os.path.join(d, "plan.md"))]
    if not dirs:
        raise PlanError(f"no session under {STATE_ROOT}; "
                        "run `plan.py init <playbook> --goal TEXT`")
    chosen = max(dirs, key=os.path.getmtime)
    print(f"plan: {os.path.join(chosen, 'plan.md')} (KIRO_SESSION_ID unset)",
          file=sys.stderr)
    return chosen


def plan_path(create=False):
    return os.path.join(session_dir(create), "plan.md")


def load_lines():
    path = plan_path()
    if not os.path.exists(path):
        raise PlanError(f"no plan at {path}; "
                        "run `plan.py init <playbook> --goal TEXT`")
    with open(path, encoding="utf-8") as f:
        return f.read().splitlines()


def save_lines(lines):
    """Renumber steps 1..N and write plan.md."""
    n = 0
    for i, line in enumerate(lines):
        m = STEP_RE.match(line)
        if m:
            n += 1
            lines[i] = f"- [{m.group(1)}] {n}. {m.group(3)}"
    with open(plan_path(), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def steps(lines):
    """Return [(line_index, state, number, text)]."""
    out = []
    for i, line in enumerate(lines):
        m = STEP_RE.match(line)
        if m:
            out.append((i, m.group(1), int(m.group(2)), m.group(3)))
    return out


def find_step(lines, n):
    for step in steps(lines):
        if step[2] == n:
            return step
    raise PlanError(f"no step {n}; `plan.py show` lists "
                    f"{len(steps(lines))} steps")


def end_of_step(lines, i):
    """Index just past step line i and its note."""
    if i + 1 < len(lines) and NOTE_RE.match(lines[i + 1]):
        return i + 2
    return i + 1


def set_state(lines, n, state, kind, note):
    if not one_line(note):
        raise PlanError(f"step {n}: {kind} note is blank")
    i, _, _, text = find_step(lines, n)
    end = end_of_step(lines, i)
    lines[i:end] = [f"- [{state}] {n}. {text}",
                    f"      - {kind}: {one_line(note)}"]


def one_line(text):
    return " ".join(text.split())


def playbook_section(name):
    """Return section lines for a playbook: heading, target, steps."""
    result = subprocess.run([sys.executable, REALMS, "path", name],
                            capture_output=True, text=True)
    if result.returncode != 0:
        raise PlanError(result.stderr.strip())
    path = result.stdout.strip()
    meta = read_frontmatter(path)
    with open(path, encoding="utf-8") as f:
        body = f.read().splitlines()
    items, in_steps = [], False
    for line in body:
        if line.startswith("## "):
            in_steps = line.strip() == "## Steps"
            continue
        if not in_steps:
            continue
        m = re.match(r"^\d+\.\s+(.*)$", line)
        if m:
            items.append(m.group(1))
        elif items and line.startswith(" ") and line.strip():
            items[-1] += " " + line.strip()
    if not items:
        raise PlanError(f"{path}: no numbered list under '## Steps'")
    section = ["", f"## Playbook: {name}", ""]
    if meta.get("route") == "skill":
        section += [f"Target skill: {meta['target']}", ""]
    section += [f"- [ ] 0. {item}" for item in items]
    return section


def cmd_init(args):
    path = plan_path(create=True)
    if os.path.exists(path) and not args.force:
        with open(path, encoding="utf-8") as f:
            open_steps = [s for s in steps(f.read().splitlines()) if s[1] == " "]
        if open_steps:
            raise PlanError(f"active plan at {path} has {len(open_steps)} open "
                            "steps; finish it, use `reroute`, or pass --force")
    section = playbook_section(args.playbook)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    lines = ["# Plan", "", f"Goal: {one_line(args.goal)}",
             "", f"Playbook: {args.playbook}"] + section
    save_lines(lines)
    print(path)


def cmd_show(args):
    print(f"<!-- {plan_path()} -->")
    print("\n".join(load_lines()))


def cmd_check(args):
    lines = load_lines()
    set_state(lines, args.n, "x", "evidence", args.evidence)
    save_lines(lines)


def cmd_skip(args):
    lines = load_lines()
    set_state(lines, args.n, "-", "skipped", args.reason)
    save_lines(lines)


def cmd_add(args):
    lines = load_lines()
    new = f"- [ ] 0. {one_line(args.text)}"
    if args.after is None:
        all_steps = steps(lines)
        at = end_of_step(lines, all_steps[-1][0]) if all_steps else len(lines)
    elif args.after == 0:
        first = steps(lines)
        at = first[0][0] if first else len(lines)
    else:
        at = end_of_step(lines, find_step(lines, args.after)[0])
    lines.insert(at, new)
    save_lines(lines)


def cmd_reroute(args):
    lines = load_lines()
    section = playbook_section(args.playbook)
    for _, state, n, _ in steps(lines):
        if state == " ":
            set_state(lines, n, "~", "superseded",
                      f"rerouted to {args.playbook}: {args.reason}")
    for i, line in enumerate(lines):
        if line.startswith("Playbook: "):
            lines[i] = f"{line} → {args.playbook}"
            break
    section[3:3] = [f"Reroute reason: {one_line(args.reason)}", ""]
    save_lines(lines + section)


def decisions_path():
    return os.path.join(os.path.dirname(plan_path()), "decisions.tsv")


def cmd_decide(args):
    lines = load_lines()
    open_steps = [s[2] for s in steps(lines) if s[1] == " "]
    row = [time.strftime("%Y-%m-%dT%H:%M:%S"),
           str(open_steps[0]) if open_steps else "-",
           one_line(args.choice), one_line(args.why),
           "no" if args.irreversible else "yes"]
    path = decisions_path()
    new_file = not os.path.exists(path)
    with open(path, "a", encoding="utf-8") as f:
        if new_file:
            f.write("\t".join(DECISION_COLUMNS) + "\n")
        f.write("\t".join(row) + "\n")


def cmd_decisions(args):
    load_lines()
    path = decisions_path()
    if not os.path.exists(path):
        print("(no decisions logged)")
        return
    with open(path, encoding="utf-8") as f:
        rows = [line.split("\t") for line in f.read().splitlines() if line]
    print("| " + " | ".join(rows[0]) + " |")
    print("|" + "|".join(" --- " for _ in rows[0]) + "|")
    for row in rows[1:]:
        print("| " + " | ".join(row) + " |")


def cmd_status(args):
    lines = load_lines()
    open_steps, blank = [], []
    for i, state, n, text in steps(lines):
        if state == " ":
            open_steps.append((n, text))
            continue
        note = lines[i + 1] if i + 1 < len(lines) else ""
        m = NOTE_RE.match(note)
        if not m or not note[m.end():].strip():
            blank.append((n, text))
    if not open_steps and not blank:
        print("all steps closed")
        return 0
    if open_steps:
        print(f"{len(open_steps)} open steps:")
        for n, text in open_steps:
            print(f"  {n}. {text}")
    if blank:
        print(f"{len(blank)} closed steps without evidence or reason:")
        for n, text in blank:
            print(f"  {n}. {text}")
    return 1


def cmd_brief(args):
    print(f"Read {WORKER} before anything else.")
    print()
    print("Goal: <one sentence>")
    print("Scope: <file paths, data shape>")
    print("Success criteria: <checkable outcome>")
    print("Files: <paths to read, not pasted content>")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init", help="create plan.md from a playbook")
    p.add_argument("playbook")
    p.add_argument("--goal", required=True)
    p.add_argument("--force", action="store_true",
                   help="overwrite a plan that still has open steps")
    p.set_defaults(func=cmd_init)

    sub.add_parser("show", help="print the plan").set_defaults(func=cmd_show)

    p = sub.add_parser("check", help="close a step with evidence")
    p.add_argument("n", type=int)
    p.add_argument("--evidence", required=True)
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("skip", help="close a step with a reason")
    p.add_argument("n", type=int)
    p.add_argument("--reason", required=True)
    p.set_defaults(func=cmd_skip)

    p = sub.add_parser("add", help="add a step (end of plan by default)")
    p.add_argument("text")
    p.add_argument("--after", type=int, help="insert after step N (0 = first)")
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("reroute", help="supersede open steps, append playbook")
    p.add_argument("playbook")
    p.add_argument("--reason", required=True)
    p.set_defaults(func=cmd_reroute)

    p = sub.add_parser("decide", help="log a decision")
    p.add_argument("--choice", required=True)
    p.add_argument("--why", required=True)
    p.add_argument("--irreversible", action="store_true")
    p.set_defaults(func=cmd_decide)

    sub.add_parser("decisions", help="print the decision log") \
        .set_defaults(func=cmd_decisions)
    sub.add_parser("status", help="exit 0 when every step is closed with a "
                   "note").set_defaults(func=cmd_status)
    sub.add_parser("brief", help="print a sub-agent prompt scaffold") \
        .set_defaults(func=cmd_brief)

    args = parser.parse_args()
    try:
        return args.func(args) or 0
    except PlanError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
