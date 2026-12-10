---
name: retro
type: flow
description: Reviews learnings queued as JSON items in ~/.kiro/retro/pending/ and applies the ones the user approves to code, skills, steering, or prompts. Applies only queued pending items; the retro steering file queues each item mid-session as soon as a lesson qualifies. Use when the user says "retro", "retrospective", "what did we learn", or "session review". Do NOT use to create or update a skill on request outside a retro — use dojo or sifu instead.
---

# Session Retrospective

Review learnings queued during the session and encode the approved ones into
code, skills, steering, or prompts. Items arrive as JSON files in the pending
folder; fixes applied outside a retro appear as `applied` in Step 6.

## Dependencies

- `uv` — runs `RETRO_TABLE`, the `scripts/retro_table/` package, with
  `rich`.
- `dojo` / `sifu` — authoring conventions (`sifu/references/`) and the
  `autochecks` lint run after each skill change.

## Parameters

- **folder** (optional): path to the retro pending directory. Default:
  `~/.kiro/retro/pending/`

## Aliases

```bash
RETRO_TABLE=~/.kiro/skills/home/retro/scripts/retro-table.sh
LIST_NS=~/.kiro/skills/home/retro/scripts/list-namespaces.py
LINT_WIDTH=~/.kiro/skills/home/retro/scripts/lint-width.py
SIFU=~/.kiro/skills/home/sifu/scripts/sifu.sh
```

- `RETRO_TABLE` manages pending items; run `--help` for its modes and the
  `--list` JSON shape.
- `LINT_WIDTH` checks steering and prompt files against the sifu line-width
  rules.
- `LIST_NS` lists skill namespaces; `LIST_NS --descriptions` prints each
  installed skill's name and description; `LIST_NS --check` validates a new
  target path (see [namespace decision](references/namespace-decision.md)).

## Invariants

These hold whatever path the flow takes.

1. Retro skill changes MUST stay out of retro sessions, because modifying the
   skill that is currently executing creates self-referential loops.
   `RETRO_TABLE` flags them deferred; leave them pending.
2. Findings MUST be generalized into durable rules, not incident-specific
   fixes, because specific details go stale while patterns endure. Ask: "If I
   strip the specific names, does the rule still hold?" Specific details
   belong in the evidence, not the rule.
3. The entire skill directory (SKILL.md + references/) MUST be read before
   proposing a skill change, because partial reads cause contradictions. The
   reads are independent; make all calls in parallel.
4. Each target group MUST get one combined concrete change that covers all
   of its findings, because separate edits to one file overlap and
   contradict each other; present alternatives only when the user asks.
5. Changes MUST NOT be written to any target until the user approves that
   group, because an unapproved edit to a skill, steering or prompt changes
   every later session without consent.
6. Items MUST be deleted only by the `key` from the latest `--list`, with
   the decision recorded through `--decision`, because the Step 6 summary is
   built from that log.
7. Before creating a skill or steering file, the user MUST confirm the
   placement (broaden an overlapping skill; steering only for rules used in
   most conversations), because a new file adds routing or per-turn cost.
8. Changes to skill files MUST follow the 80-char prose, aligned table and
   single-line frontmatter rules of the sifu style guide in
   `~/.kiro/skills/home/sifu/references/style.md`, because the lint in
   Step 5 rejects anything else.
9. The flow MUST stop after 3 failed apply attempts and report status
   `BLOCKED` with what was tried, because further retries of a failing
   apply or lint fix loop without progress.

## Workflow

The steps below are the default path. The operator MAY redirect at any point:
skip, repeat, reorder, or add a step. Announce each change in one line before
acting, and confirm first when it would break an invariant.

### Step 1: Load Learnings

Goal: load every pending item.

1. Load the items:

   ```bash
   $RETRO_TABLE --dir <folder> --list
   ```

   Exit 1 means some files were skipped; the `error:` lines name them. Note
   them for the Step 6 summary.

On completion: proceed to Step 2.

### Step 2: Pre-check

Goal: drop findings that are already encoded.

1. Read the target of every skill/update, steering/update and code/update
   finding; for a code target read the item's `target_path` from `--list`.
   The reads are independent; make all calls in parallel.
2. Ultrathink, then decide for each finding: novel or already covered
   (encoded in the target, or a duplicate of another finding).
3. Tell the user which findings are covered, one line each with the file
   that already encodes it. STOP and wait for the user to confirm.
4. Delete only the confirmed findings in one call, using keys from the
   latest `--list`:

   ```bash
   $RETRO_TABLE --dir <folder> --delete <key> [<key> ...] --decision covered
   ```

On completion: proceed to Step 3.

### Step 3: Dashboard

Goal: show the actionable target groups and let the user pick one.

1. Count the actionable findings:

   ```bash
   $RETRO_TABLE --dir <folder> --count --min-severity medium --exclude-deferred
   ```

   It prints `0`: say "No actionable learnings from this session." and go
   to Step 6.

2. Run the dashboard:

   ```bash
   $RETRO_TABLE --dir <folder>
   ```

3. Show the script output unchanged, then append the prompt below.

   ```
   → Pick a group (G<n>) to start, or "all" to go through each
   ```

4. STOP and wait for the user.

On completion: proceed to Step 4.

### Step 4: Propose One Group

Goal: get an apply, skip or drop decision for the selected target group.

1. Read the group's target once, per Invariant 3; for a code group read
   the item's `target_path` from `--list` and nearby files. The reads are
   independent; make all calls in parallel.
2. Ultrathink over all of the group's findings to form one combined change.
3. Show the change in the block below and ask **apply / skip / drop #N?**

   ```
   ## [G<n>] <area>: <target>
   **Path:** ~/.kiro/skills/<ns>/<skill-name>/SKILL.md  (code: <target_path>)
   - [#N] <title> (<action>, <severity>) — <evidence>
   - [#M] <title> (<action>, <severity>) — <evidence>
   **Proposed change:** <one combined diff covering every finding above>
   ```

4. STOP and wait for the user.

On completion: proceed to Step 5.

### Step 5: Apply One Group

Goal: write the approved change and record the group's decisions.

1. On apply, make the combined change in one edit per [Rules](#rules),
   leaving out any dropped findings.

2. On apply, run the lint matching the target kind. Skill:

   ```bash
   $SIFU autochecks <skill-dir> --format text
   ```

   Pass: `Summary: 0 errors`. Steering or prompt file:

   ```bash
   $LINT_WIDTH <file>
   ```

   Pass: exit 0, no output. Code: run the lint/test commands from the
   project's AGENTS.md or README; when none exist, ask the user for the
   commands, then STOP and wait for the user. Pass: every command exits 0.

3. Fix every error the lint reports.

4. Rerun the lint from sub-step 2 until its pass criteria hold.

5. Delete the group's items by key from the latest `--list`, one call per
   decision. Dropped findings are `skipped` unless the user asks to keep
   them pending:

   ```bash
   $RETRO_TABLE --dir <folder> --delete <key> [<key> ...] \
       --decision <applied|skipped>
   ```

6. Re-display the dashboard with `$RETRO_TABLE --dir <folder>`; it also
   shows items added during the session.

7. STOP and wait for the next pick, then re-enter Step 4.

When no groups remain: proceed to Step 6.

### Step 6: Summary & Cleanup

Goal: report every decision and confirm the pending folder is empty.

1. Print the summary from the decision log, plus any files Step 1 skipped:

   ```bash
   $RETRO_TABLE --dir <folder> --summary
   ```

2. Check that nothing but deferred items is left:

   ```bash
   $RETRO_TABLE --dir <folder> --count --exclude-deferred
   ```

   Pass: prints `0`; the flow is done.

3. On fail, show the remaining items with `$RETRO_TABLE --dir <folder>` and
   ask whether to process or discard them.

4. STOP and wait for the user.

5. Process: re-enter Step 4. Discard: delete them with keys from a fresh
   `--list`, then rerun sub-step 2:

   ```bash
   $RETRO_TABLE --dir <folder> --delete <key> [<key> ...] --decision skipped
   ```

## Rules

### Apply

- code/update: take the item's `target_path` from `--list`, read the
  target and nearby files, edit it with `str_replace` or `fs_write`, then
  verify with the lint/test commands in that project's AGENTS.md or README;
  when none exist, ask the user for the commands, then STOP and wait for
  the user. Make only the change the finding requires; add no helpers,
  files or defensive code for hypothetical cases.
- code/new: take the item's `target_path` from `--list`, read the
  neighboring files and follow their conventions, create the file, then
  verify as for code/update. Make only the change the finding requires;
  add no helpers, files or defensive code for hypothetical cases.
- skill/update: read the full target skill directory, then apply the change
  with `fs_write` or `str_replace`. Put content in SKILL.md only when every
  run needs it; otherwise add it to a `references/` file linked from the
  step that uses it.
- skill/new: search installed skills for overlapping scope with
  `$LIST_NS --descriptions`. If one overlaps, ask whether to broaden it
  instead and STOP and wait for the user; when accepted, handle the finding
  as skill/update on that skill. Otherwise load
  [namespace decision](references/namespace-decision.md), then create
  `SKILL.md` at the checked path following
  `~/.kiro/skills/home/sifu/references/authoring.md` (frontmatter, trigger
  phrases, completion status section).
- steering/update: read the target and place the content in the cheapest
  tier that fits: steering is paid every turn, SKILL.md on activation, a
  reference file only when read. Move content to a skill when it is not
  needed in most conversations, then apply with `fs_write`.
- steering/new: ask the user whether the rule applies to most
  conversations and STOP and wait; if not, handle the finding as
  skill/update or skill/new. Otherwise load
  [namespace decision](references/namespace-decision.md), then create
  `{name}.md` at the checked path.
- prompt/update: read the target prompt in `~/.kiro/prompts/`, apply the
  change with `fs_write`.
- prompt/new: check the path with `$LIST_NS --check --area prompt --name
  {name}`, then create the file at the printed path. Prompts are flat, so
  no namespace selection is required.

## Completion

| Status               | Criteria                                                              |
| -------------------- | --------------------------------------------------------------------- |
| `DONE`               | measure: `--count --exclude-deferred` prints 0 and `--summary` lists  |
|                      | every deleted item as applied, skipped or covered;                    |
|                      | intent: every pending learning was shown to the user and decided      |
| `DONE_WITH_CONCERNS` | measure: `--count` prints 0 but a script exited non-zero (skipped     |
|                      | files, lint unavailable); intent: decisions recorded, tooling needs a |
|                      | retro                                                                 |
| `BLOCKED`            | measure: `RETRO_TABLE` cannot read the folder or a target is          |
|                      | unreadable; intent: no change can be applied safely                   |
| `NEEDS_CONTEXT`      | measure: an item names a skill or target that no longer exists;       |
|                      | intent: the user must say where the learning belongs                  |

- Stop after 3 failed apply attempts and report `BLOCKED` per Invariant 9.
