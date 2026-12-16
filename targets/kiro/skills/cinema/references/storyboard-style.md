# Storyboard Style

The bar the storyboard is written to and reviewed against.

## Audience and length

- The viewer is the operator, who knows the domain. Use the fewest words that
  land the point; skip definitions they already know.
- Aim for 60-180 s in total. This is a soft target: run longer when the
  brief needs it, and never cut content or raise a review note only to meet
  it. When trimming, cut a beat before you shorten every beat.
- One idea per beat: 1-2 spoken sentences over one visual.

## Picking the visual

| Kind      | Use when                          | Limits                      |
| --------- | --------------------------------- | --------------------------- |
| `code`    | the point lives in specific lines | at most 12 lines per beat   |
| `diagram` | structure, flow, or ownership     | at most ~10 nodes           |
| `text`    | a claim with no better picture    | at most 4 bullets, ~8 words |

- Highlight exactly what the narration names: `highlight` lines for code, a
  coloured `color`/`penwidth`/`fontcolor` on the focus node or edge for diagrams
  (`#4fc1ff` matches the slide accent).
- Reuse one diagram across beats and move the highlight, so the viewer keeps
  their bearings; change the picture only when the idea changes.
- Code beats cite `source_path` plus a line range; the renderer quotes the file,
  so never paste code into the storyboard.

## Narration that the voice can say

The offline voice skips words it cannot pronounce, silently. Write them the way
they are said:

| Written    | Narrate as       |
| ---------- | ---------------- |
| CamelCase  | split: `LW lock` |
| `Redshift` | `Red shift`      |
| `ffmpeg`   | `eff eff em peg` |
| `uv`       | `you vee`        |
| `concat`   | `con cat`        |

All-caps acronyms (`PADB`, `XID`) are spelled letter by letter and need no
change. All-caps terms said as words (`VARCHAR` as "var char") are fixed by
`PRONUNCIATIONS` in `scripts/voice.py`; write them as is and add new ones
there. The subtitles show the narration as written, and the slide carries the
real spelling.
