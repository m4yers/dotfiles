# /// script
# requires-python = ">=3.11,<3.12"
# dependencies = ["faster-whisper", "imageio-ffmpeg<0.8", "pillow", "pyyaml"]
# [tool.uv]
# no-build = true
# ///
# No lockfile, on purpose: `uv lock --script` resolves for every platform and
# locks manylinux_2_28 wheels (torch, numpy, onnxruntime) that cannot install
# on this glibc 2.26 host; unlocked `uv run --script` resolves for the host.
"""Deterministic checks on the encoded video plus contact sheets.

Usage: check.py <input.yaml> <output.yaml>   (cwd = task workdir)

input.yaml:  {video_path, expected_s, beat_times: [{beat_id, start_s, end_s, unspoken}],
              storyboard: <schemas/storyboard.yaml>}
output.yaml: {check: <schemas/check.yaml>}

Python is pinned to 3.11 because onnxruntime (a faster-whisper dependency)
has cp311 wheels for glibc 2.17 only up to 1.16.3; newer ones need 2.28.
"""
import difflib
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import imageio_ffmpeg
import yaml
from faster_whisper import WhisperModel
from PIL import Image, ImageDraw, ImageFont

from storyboard_check import MARKUP_RE
from assemble import FONTS_DIR

FF = imageio_ffmpeg.get_ffmpeg_exe()
# 0.25 s: AAC priming plus concat rounding measured under 0.1 s.
DURATION_TOLERANCE_S = 0.25
# Below 0.6 the audio is truncated or garbled; 0.6-0.9 is usually base.en
# mishearing domain jargon, so it is a finding, not a failure.
HARD_RATIO, SOFT_RATIO = 0.6, 0.9
# 12 thumbnails per sheet (4x3 at 640x360) keep each sheet one readable image.
COLS, ROWS, TW, TH = 4, 3, 640, 360
FONT = f"{FONTS_DIR}/DejaVuSans-Bold.ttf"
# Slide content must end above the bottom 24 px; a pixel there brighter than
# the #1e1e1e background by more than 40 levels (well past x264 noise) means
# the slide overflowed and the page clipped it.
EDGE_ROWS, BG_LEVEL, EDGE_DELTA = 24, 0x1E, 40
# 16 Whisper threads: base.en on a 111 s clip measured 5.8 s at the default
# 4, 3.1 s at 16, and 3.4 s at 32, with the same transcript.
WHISPER_THREADS = min(16, os.cpu_count() or 1)


def probe(video: str) -> tuple[float, bool, str]:
    info = subprocess.run([FF, "-hide_banner", "-i", video],
                          capture_output=True, text=True).stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info)
    if not m:
        sys.exit(f"check: cannot read duration of {video}:\n{info[-500:]}")
    duration = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])
    streams = [ln.strip() for ln in info.splitlines() if "Stream #" in ln]
    v_ok = any("Video: h264" in s and "yuv420p" in s and "1920x1080" in s for s in streams)
    a_ok = any("Audio: aac" in s for s in streams)
    return duration, v_ok and a_ok, "; ".join(streams)


def words(text: str) -> list[str]:
    text = MARKUP_RE.sub(r"\1", text)  # compare the written word, not its phonemes
    return re.sub(r"[^a-z0-9' ]", " ", text.lower()).split()


def transcribe(video: str, work: Path, hotwords: str | None) -> str:
    wav = work / "check16k.wav"
    subprocess.run([FF, "-y", "-loglevel", "error", "-i", video, "-vn", "-ac", "1",
                    "-ar", "16000", str(wav)], check=True)
    model = WhisperModel("base.en", device="cpu", compute_type="int8",
                         cpu_threads=WHISPER_THREADS)
    segments, _ = model.transcribe(str(wav), hotwords=hotwords)
    return " ".join(s.text.strip() for s in segments)


def clipped(frame: Image.Image) -> bool:
    w, h = frame.size
    band = frame.convert("L").crop((0, h - EDGE_ROWS, w, h))
    return max(band.getdata()) > BG_LEVEL + EDGE_DELTA


def sheets(video: str, beat_times: list[dict], work: Path,
           findings: list[str]) -> list[dict]:
    thumbs = work / "thumbs"
    thumbs.mkdir(exist_ok=True)

    def grab(bt: dict) -> None:  # one ffmpeg seek per beat, all in parallel
        mid = (bt["start_s"] + bt["end_s"]) / 2
        subprocess.run([FF, "-y", "-loglevel", "error", "-ss", f"{mid:.3f}", "-i", video,
                        "-frames:v", "1", str(thumbs / f"{bt['beat_id']}.png")], check=True)

    with ThreadPoolExecutor(len(beat_times)) as pool:
        list(pool.map(grab, beat_times))
    font = ImageFont.truetype(FONT, 22)
    out, per = [], COLS * ROWS
    for n in range(0, len(beat_times), per):
        group = beat_times[n:n + per]
        sheet = Image.new("RGB", (COLS * TW, ((len(group) - 1) // COLS + 1) * TH), "#444")
        for i, bt in enumerate(group):
            frame = Image.open(thumbs / f"{bt['beat_id']}.png")
            if clipped(frame):
                findings.append(f"{bt['beat_id']}: content reaches the bottom edge and is "
                                "likely clipped; cut lines or bullets")
            x, y = (i % COLS) * TW, (i // COLS) * TH
            sheet.paste(frame.resize((TW, TH)), (x, y))
            draw = ImageDraw.Draw(sheet)
            draw.rectangle((x, y + TH - 34, x + TW, y + TH), fill="#000")
            draw.text((x + 8, y + TH - 30), bt["beat_id"], font=font, fill="#ffd700")
        path = work / f"contact-{n // per + 1}.png"
        sheet.save(path)
        out.append({"png": str(path), "beat_ids": [bt["beat_id"] for bt in group]})
    return out


def main(inp_path: str, out_path: str) -> None:
    doc = yaml.safe_load(Path(inp_path).read_text())
    video, expected = doc["video_path"], float(doc["expected_s"])
    work = Path.cwd().resolve()
    duration, streams_ok, streams = probe(video)
    narration = " ".join(b["narration"] for s in doc["storyboard"]["scenes"] for b in s["beats"])
    transcript = transcribe(video, work, " ".join(w for w, _ in MARKUP_RE.findall(narration))
                            or None)  # Whisper spells marked-up words as written
    ratio = round(difflib.SequenceMatcher(None, words(narration), words(transcript)).ratio(), 3)
    findings = []
    if not streams_ok:
        findings.append(f"streams not h264 yuv420p 1920x1080 + aac: {streams}")
    if abs(duration - expected) > DURATION_TOLERANCE_S:
        findings.append(f"duration {duration:.2f}s differs from expected {expected:.2f}s")
    if ratio < SOFT_RATIO:
        findings.append(f"transcript matches narration at {ratio} (< {SOFT_RATIO})")
    for bt in doc["beat_times"]:
        if bt["unspoken"]:
            findings.append(f"{bt['beat_id']}: Kokoro skipped {bt['unspoken']}; mark them "
                            "up as [word](/phonemes/) with voice.py --phonemes")
    check = {
        "hard_ok": streams_ok and abs(duration - expected) <= DURATION_TOLERANCE_S
                   and ratio >= HARD_RATIO,
        "streams_ok": streams_ok, "duration_s": round(duration, 3), "expected_s": expected,
        "transcript": transcript, "transcript_ratio": ratio,
        "contact_sheets": sheets(video, doc["beat_times"], work, findings), "findings": findings,
    }
    Path(out_path).write_text(yaml.safe_dump({"check": check}, sort_keys=False))


if __name__ == "__main__":
    main(*sys.argv[1:3])
