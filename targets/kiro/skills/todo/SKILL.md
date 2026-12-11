---
name: todo
type: interface
description: Manages a markdown checkbox todo list file via a Python script API: create, delete, next, insert, append, cross, strike. Use when the user says "todo", "todo list", "next todo", "cross off".
---

## Invocation

```bash
TODO=~/.kiro/skills/home/todo/scripts/todo.py
$TODO <command> <path> [arg]
```

Every command except `help` takes `<path>` as its first argument.

## API

| Command  | Args               | Output                      |
|----------|--------------------|-----------------------------|
| `help`   | —                  | usage text                  |
| `create` | `<path> <title>`   | —                           |
| `delete` | `<path>`           | —                           |
| `next`   | `<path>`           | current item text on stdout |
| `append` | `<path> <text>`    | —                           |
| `insert` | `<path> <text>`    | —                           |
| `cross`  | `<path> <comment>` | —                           |
| `strike` | `<path> <comment>` | —                           |

## Commands

### todo help

Prints usage: commands, file format, and exit codes.

```bash
$TODO help
```

### todo create

Starts a new empty list with a title. Fails when the file already exists.

```bash
$TODO create /tmp/plan.md "Release plan"
```

### todo delete

Deletes the list. Callers MUST first check the file with `$TODO next <path>`
and confirm the path with the user, because `delete` cannot be undone.

```bash
$TODO delete /tmp/plan.md
```

### todo next

Prints the current item. Fails when no open item remains.

```bash
ITEM=$($TODO next /tmp/plan.md)
```

### todo append

Adds an open item at the end of the list.

```bash
$TODO append /tmp/plan.md "Write release notes"
```

### todo insert

Adds an open item before the current one; the new item becomes current.

```bash
$TODO insert /tmp/plan.md "Fix the failing test first"
```

### todo cross

Marks the current item done, with a comment.

```bash
$TODO cross /tmp/plan.md "Merged in CR 1234"
```

### todo strike

Marks the current item skipped, with a comment.

```bash
$TODO strike /tmp/plan.md "Not needed after the redesign"
```
