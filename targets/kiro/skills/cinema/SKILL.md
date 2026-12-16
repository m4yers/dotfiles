---
name: cinema
type: workflow
description: Renders a narrated film of code, architecture, or an idea with timed slides, offline voice, and karaoke subtitles. Use when the user says "cinema", "make a film", "film this".
---

# Cinema

Explains code, architecture, a feature, or an idea to the operator as a short
narrated video saved under `~/.kiro-cinema/`.

## Parameters

- **subject** (required): one line naming what to explain, taken from the
  invocation or the conversation.
- **brief** (optional): facts, emphasis, and decisions the conversation
  already established; empty when there are none.
- **sources** (optional): absolute paths of files or directories to study;
  pass one `--set 'sources[]=<path>'` per path, none for a pure idea.

## Rules

1. A `ready` batch with exactly one agent task MAY run inline: read its
   `prompt_path`, follow it, write the output, then `runtime complete`.
   Two or more agent tasks MUST go to parallel sub-agents.
2. A failed task aborts the run; report BLOCKED with `error_path`, do not
   re-run it.
3. `runtime complete` MUST run only after the agent's result is back and
   its `output_path` is non-empty, because a `complete` issued in parallel
   with the agent's work marks the task done on stale or missing output.
   Chain it after the write with `&&` instead of spending a turn on it.
4. Run without operator interaction: take `subject` from the invocation or
   the conversation and put what the conversation established into
   `brief`.

## Workflow

### Step 1: Ingest

1. Set tiling activity:
   ```bash
   CINE_TILING=~/.kiro/skills/home/tiling/scripts/run-ttm.sh
   $CINE_TILING activity set "cinema(<slug>): Ingest"
   ```
2. Set up aliases, caller state, and the tiling layout:
   ```bash
   CINE_SKILLS=~/.kiro/skills
   CINE_ROOT=$CINE_SKILLS/home/cinema
   CINE_LOOM=$CINE_SKILLS/home/loomv2/scripts/loom.sh
   CINE_SUBJECT='<one line: what to explain>'
   CINE_BRIEF='<what the conversation established, or empty>'
   eval "$($CINE_TILING layout build)"
   ```
3. Init the run (auto workdir under `/tmp/cinema/`):
   ```bash
   CINE_WD=$($CINE_LOOM runtime init \
       --loom-root "$CINE_ROOT/loom" \
       --set subject="$CINE_SUBJECT" --set brief="$CINE_BRIEF" \
       --set 'sources[]=<abs path>')
   ```
4. If `runtime init` fails: NEEDS_CONTEXT. On success: proceed to Step 2.

### Step 2: Drive the loop

1. Set tiling activity:
   ```bash
   $CINE_TILING activity set "cinema(<slug>): Drive the loop"
   ```
2. Advance the graph; tool tasks run inside this call:
   ```bash
   $CINE_LOOM runtime next "$CINE_WD"
   ```
   Non-zero exit: BLOCKED, stderr carries `{failed_task, error_path}`.
   `done: true`: go to sub-step 5.
3. Run every `ready[]` entry (all `kind: agent`) per the agent-dispatch
   helper; entries in one batch are independent, so dispatch them in
   parallel.
4. After each entry's result is back, complete it and advance in one
   command; an inline task appends this to its `output add` with `&&`.
   This is sub-step 2 again:
   ```bash
   $CINE_LOOM runtime complete "$CINE_WD" <task-address> && \
       $CINE_LOOM runtime next "$CINE_WD"
   ```
   Pass: it prints `ok`, then the `runtime next` result. Non-zero exit
   before `ok`: BLOCKED with the task's `schema-error.yaml`.
5. Set tiling activity to Done, then read `publish-output`'s
   `output.yaml` and report its `status`, `video_path`, `duration_s`,
   `open_notes`, and `pronunciations` per `## Completion`:
   ```bash
   $CINE_TILING activity set "cinema(<slug>): Done"
   ```

## Helper: Dispatch agent task

A batch with exactly one agent task runs inline: `fs_read` its
`prompt_path`, follow it, and write the output with the `output init` /
`output add` commands it gives. Otherwise dispatch each entry to the
`trusted-opus` sub-agent (file read/write and shell), all entries in
parallel, with a prompt telling the sub-agent to `fs_read` the
`prompt_path` and follow it.

When a sub-agent returns, `fs_read` its `output_path`. Empty or missing:
re-dispatch it once, then report BLOCKED with the task address and its
`output_path`.

A completion notice can be lost: re-check each pending `output_path` every 5
minutes and complete its task as soon as it holds every `output.required` key.
After 3 checks with no output, report BLOCKED with the task address and the
`output_path`.

## References

- [Storyboard style](references/storyboard-style.md): the bar `story-write`
  writes to and `video-review` judges against.

## Completion

| Status               | Criteria                                                   |
|----------------------|------------------------------------------------------------|
| `DONE`               | `publish-output` status `DONE`: the mp4 in                 |
|                      | `~/.kiro-cinema/` explains the subject per the brief,      |
|                      | judged by the subject-aware review pass on top of the hard |
|                      | checks; report its path and duration                       |
| `DONE_WITH_CONCERNS` | `publish-output` status `DONE_WITH_CONCERNS`: mp4 copied   |
|                      | with hard checks passed, but the review loop ran out of    |
|                      | fuel before the video explained the subject; list          |
|                      | `open_notes`                                               |
| `BLOCKED`            | `runtime next` non-zero (report `error_path`), or          |
|                      | `publish-output` status `BLOCKED`: hard checks still       |
|                      | failed on the last round and nothing was copied            |
| `NEEDS_CONTEXT`      | No subject in the invocation or the conversation, or       |
|                      | `runtime init` rejected the parameters                     |

With any status, a non-empty `pronunciations` lists words Kokoro could not say.
Print each one and suggest adding it to `PRONUNCIATIONS` in `scripts/voice.py`
as a `"<word>": "<phonemes>",` line, so later films say it without markup.
