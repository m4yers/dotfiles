# Storyboard Style

The bar the storyboard is written to and reviewed against.

## Audience and length

- The viewer is the operator, who knows the domain. Skip definitions they
  already know.
- Aim for 60-180 s in total. This is a soft target: run longer when the brief
  needs it, and never cut content or raise a review note only to meet it. When
  trimming, cut a beat before you shorten every beat.
- One idea per beat: 1-2 spoken sentences over one visual.

## Voice

Talk the way you would explain it to a teammate at a whiteboard, not the way a
design doc reads.

- Use contractions, "you" and "we", and everyday verbs: "it hands the batch
  off", not "the batch is dispatched".
- Say the point first, in short sentences. Casual is not padded: use the fewest
  words that land the point, with no warm-up lines, jokes, or "let's dive in".
- Say what a thing does before you name it, so the beat lands for someone who
  has not opened the file.

## Picking the visual

Show a picture whenever one explains the idea. A viewer takes in a shape at a
glance but reads code line by line, and the narration keeps moving while they
do.

| Kind      | Use when                          | Limits                      |
| --------- | --------------------------------- | --------------------------- |
| `diagram` | structure, flow, or state changes | at most ~10 nodes           |
| `image`   | charts, timelines, screenshots    | one idea per image          |
| `code`    | the exact lines are the point     | at most 12 lines per beat   |
| `text`    | a claim with no better picture    | at most 4 bullets, ~8 words |

- Code is the point when the viewer has to see the lines themselves: the one
  condition behind a bug, a signature callers type, a config value. Test every
  code beat: name the highlighted line its narration points at and what the
  viewer reads there. When the narration only says what the code does, no such
  line exists, so draw it as a diagram or image instead.
- Highlight exactly what the narration names: `highlight` lines for code, a
  coloured `color`/`penwidth`/`fontcolor` on the focus node or edge for diagrams
  (`#4fc1ff` matches the slide accent).
- Reuse one diagram across beats and move the highlight, so the viewer keeps
  their bearings; change the picture only when the idea changes.
- Code beats cite `source_path` plus a line range; the renderer quotes the file,
  so never paste code into the storyboard.
- Image beats cite `source_path`, an absolute `.png`, `.jpg`, `.gif`, or `.svg`
  file. Use one from the sources when it shows the point, such as a screenshot
  or a figure. Otherwise draw an SVG for what graphviz draws badly: bar charts
  of timings, timelines, byte or memory layouts, before and after side by side.
- A drawn SVG fills the space under a one-line title with a `0 0 1640 680`
  viewBox. Keep the background transparent, text `#e6e6e6` in DejaVu Sans at
  32px or larger, lines `#9aa0a6`, and the focus in `#4fc1ff`.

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
change. Words in `PRONUNCIATIONS` in `scripts/voice.py` (`VARCHAR` as "var
char") are said right as written. Every other word the voice cannot say is
listed by `voice.py --check`; mark each up as `[Kiro](/kˈi ɹˈO/)`, with the
phonemes `voice.py --phonemes 'key row'` prints for a respelling. The subtitles
show the narration as written, so a marked-up word keeps its real spelling, and
the run reports it so the operator can add it to `PRONUNCIATIONS`.
