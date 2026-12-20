# /// script
# requires-python = ">=3.11,<3.12"
# dependencies = ["imageio-ffmpeg<0.8", "pyyaml"]
# [tool.uv]
# no-build = true
# ///
# No lockfile, on purpose: `uv lock --script` resolves for every platform and
# locks manylinux_2_28 wheels (torch, numpy, onnxruntime) that cannot install
# on this glibc 2.26 host; unlocked `uv run --script` resolves for the host.
"""Hold each frame for its beat, add top karaoke subtitles, encode mp4.

Usage: assemble.py <input.yaml> <output.yaml>   (cwd = task workdir)

input.yaml:  {frames: [{beat_id, png}],
              beats: <schemas/voice-beats.yaml>}
output.yaml: {video_path, expected_s, subs_path,
              beat_times: [{beat_id, start_s, end_s, unspoken}]}

imageio-ffmpeg is pinned below 0.8 because 0.8.x wheels need glibc 2.28
and this host has 2.26; 0.7 bundles a static ffmpeg 7.0.2 with libass.
"""
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import yaml

W, H = 1920, 1080
# 30 fps: stills need no more, and QuickTime plays it everywhere.
FPS = 30
# CRF 20: visually lossless for flat slides at ~150 kb/s with -tune stillimage.
CRF = "20"
# 160 kb/s AAC: transparent for 24 kHz mono speech with headroom.
AUDIO_BITRATE = "160k"
def _fonts_dir() -> str:
    """The first folder holding DejaVu Sans: the Linux host's, else macOS's
    (brew install --cask font-dejavu puts it in ~/Library/Fonts)."""
    for d in ("/usr/share/fonts/dejavu", Path.home() / "Library/Fonts", "/Library/Fonts"):
        if (Path(d) / "DejaVuSans-Bold.ttf").is_file():
            return str(d)
    sys.exit("assemble: DejaVu Sans not found (Linux: /usr/share/fonts/dejavu; "
             "macOS: brew install --cask font-dejavu)")


FONTS_DIR = _fonts_dir()  # check.py reads its label font from here too
# A subtitle line holds at most 7 words: one glance at 54 px across 1920 px.
LINE_WORDS = 7
# Clauses under 3 words join a neighbour so no word sits alone on screen.
MIN_CLAUSE_WORDS = 3
HIGHLIGHT = r"{\c&H00D7FF&}"  # ASS BGR: amber for the spoken word
PLAIN = r"{\c&HFFFFFF&}"
ASS_HEADER = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Top,DejaVu Sans,54,&H00FFFFFF,&H00FFFFFF,&H00000000,&HA0000000,1,0,0,0,100,100,0,0,3,14,0,8,80,80,50,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def ts(t: float) -> str:
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def lines_of(words: list[dict]) -> list[list[dict]]:
    clauses, cur = [], []
    for w in words:
        cur.append(w)
        if w["w"][-1] in ".!?,;:":
            clauses.append(cur)
            cur = []
    merged = []
    for c in clauses + ([cur] if cur else []):
        short = len(c) < MIN_CLAUSE_WORDS or (merged and len(merged[-1]) < MIN_CLAUSE_WORDS)
        if merged and short and len(merged[-1]) + len(c) <= LINE_WORDS:
            merged[-1] = merged[-1] + c
        else:
            merged.append(c)
    lines = []
    for c in merged:  # split each clause into equal lines of <= LINE_WORDS
        size = -(-len(c) // -(-len(c) // LINE_WORDS))
        lines += [c[i:i + size] for i in range(0, len(c), size)]
    return lines


def events(beats: list[dict]) -> list[str]:
    out, offset = [], 0.0
    for beat in beats:
        for line in lines_of(beat["words"]):
            text = [w["w"].replace("{", "(").replace("}", ")").replace("\\", "/") for w in line]
            for k, w in enumerate(line):
                end = line[k + 1]["s"] if k + 1 < len(line) else w["e"]
                shown = " ".join(f"{HIGHLIGHT}{t}{PLAIN}" if j == k else t
                                 for j, t in enumerate(text))
                out.append(f"Dialogue: 0,{ts(offset + w['s'])},{ts(offset + end)},"
                           f"Top,,0,0,0,,{shown}")
        offset += beat["duration_s"]
    return out


def main(inp_path: str, out_path: str) -> None:
    doc = yaml.safe_load(Path(inp_path).read_text())
    frames, beats = doc["frames"], doc["beats"]
    if [f["beat_id"] for f in frames] != [b["beat_id"] for b in beats]:
        sys.exit("assemble: frames and beats list different beat ids")
    work = Path.cwd().resolve()
    subs = work / "subs.ass"
    subs.write_text(ASS_HEADER + "\n".join(events(beats)) + "\n")
    frame_list, audio_list = work / "frames.txt", work / "audio.txt"
    rows = [f"file '{f['png']}'\nduration {b['duration_s']:.3f}" for f, b in zip(frames, beats)]
    # The concat demuxer ignores the last duration unless the file repeats.
    frame_list.write_text("\n".join(rows) + f"\nfile '{frames[-1]['png']}'\n")
    audio_list.write_text("".join(f"file '{b['wav']}'\n" for b in beats))
    expected = round(sum(b["duration_s"] for b in beats), 3)
    video = work / "video.mp4"
    # yuv420p before fps converts each still once instead of every
    # duplicated frame; ass then draws on yuv per output frame.
    subprocess.run([
        imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-hide_banner", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(frame_list),
        "-f", "concat", "-safe", "0", "-i", str(audio_list),
        "-vf", f"format=yuv420p,fps={FPS},ass=subs.ass:fontsdir={FONTS_DIR}",
        "-c:v", "libx264", "-tune", "stillimage", "-crf", CRF,
        "-c:a", "aac", "-b:a", AUDIO_BITRATE, "-movflags", "+faststart",
        "-t", f"{expected:.3f}", str(video)], check=True, cwd=work)
    times, t = [], 0.0
    for b in beats:
        times.append({"beat_id": b["beat_id"], "start_s": round(t, 3),
                      "end_s": round(t + b["duration_s"], 3), "unspoken": b["unspoken"]})
        t += b["duration_s"]
    out = {"video_path": str(video), "expected_s": expected,
           "subs_path": str(subs), "beat_times": times}
    Path(out_path).write_text(yaml.safe_dump(out, sort_keys=False))


if __name__ == "__main__":
    main(*sys.argv[1:3])
