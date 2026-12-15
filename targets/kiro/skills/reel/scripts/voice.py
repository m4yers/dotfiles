# /// script
# requires-python = ">=3.11,<3.12"
# dependencies = [
#   "kokoro>=0.9.4",
#   "soundfile",
#   "torch",
#   "pyyaml",
#   "en-core-web-sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl",
# ]
# [[tool.uv.index]]
# name = "pytorch-cpu"
# url = "https://download.pytorch.org/whl/cpu"
# explicit = true
# [tool.uv.sources]
# torch = { index = "pytorch-cpu" }
# [tool.uv]
# no-build = true
# ///
# No lockfile, on purpose: `uv lock --script` resolves for every platform and
# locks manylinux_2_28 wheels (torch, numpy, onnxruntime) that cannot install
# on this glibc 2.26 host; unlocked `uv run --script` resolves for the host.
"""Voice every storyboard beat with Kokoro, offline after the first run.

Usage: voice.py <input.yaml> <output.yaml>   (cwd = task workdir)

input.yaml:  {storyboard: <schemas/storyboard.yaml>}
output.yaml: {beats: <schemas/voice-beats.yaml>}
             wav is absolute; duration_s includes the trailing pause;
             word times are seconds from the beat's start; unspoken lists
             words Kokoro skipped.

Dependency pins: no-build because numpy sdists need GCC >= 10.3 (host
has 7.3); torch from the CPU index because the PyPI wheel drags in CUDA.
Kokoro's espeak-ng fallback cannot load here (no espeakng-loader build
loads on glibc 2.26: they need GLIBC_2.29, GLIBCXX_3.4.29, or libpcaudio),
so Kokoro skips out-of-dictionary words silently; unspoken reports them.
"""
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
import yaml
from kokoro import KPipeline

VOICE = "af_nova"  # operator's choice
RATE = 24000  # Kokoro's fixed output sample rate
# 0.9x Kokoro's default rate reads as deliberate without dragging.
SPEED = 0.95
# Each sentence is voiced as its own chunk so a gap can follow it; Kokoro
# alone runs sentences together.
SENTENCE_SPLIT = r"(?<=[.!?;:])\s+"
# 0.35 s after a sentence reads as a full stop; 0.6 s between beats lets the
# new slide register; 0.8 s after the last beat lets the final frame land
# before the video ends.
SENTENCE_GAP_S, PAUSE_S, TAIL_S = 0.35, 0.6, 0.8
# Terms Kokoro mispronounces, mapped to Misaki phonemes. Kokoro spells
# all-caps words letter by letter and skips words missing from its
# dictionary ("var", "struct", "segfault"), so a respelling cannot fix
# these; the inline [word](/phonemes/) form keeps the written word as the
# token, so subtitles still show it.
PRONUNCIATIONS = {
    "VARCHAR": "vˈɑɹ ʧˈɑɹ",
    "VARBYTE": "vˈɑɹ bˈIt",
    "RAFF": "ɹˈæf",
    "JIT": "ʤˈɪt",
    "struct": "stɹˈʌkt",
    "structs": "stɹˈʌkts",
    "segfault": "sˈɛɡfˌɔlt",
    "segfaults": "sˈɛɡfˌɔlts",
    "segfaulted": "sˈɛɡfˌɔltəd",
    "nullable": "nˈʌləbəl",
}
PRONOUNCE_RE = re.compile(r"\b(" + "|".join(PRONUNCIATIONS) + r")\b")


def pronounce(text: str) -> str:
    return PRONOUNCE_RE.sub(lambda m: f"[{m[1]}](/{PRONUNCIATIONS[m[1]]}/)", text)


def speak(pipe: KPipeline, text: str) -> tuple[np.ndarray, list[dict], list[str]]:
    chunks, words, unspoken, offset = [], [], [], 0.0
    for result in pipe(pronounce(text), voice=VOICE, speed=SPEED, split_pattern=SENTENCE_SPLIT):
        audio = result.audio.numpy()
        if chunks:
            gap = np.zeros(int(SENTENCE_GAP_S * RATE), dtype=audio.dtype)
            chunks.append(gap)
            offset += len(gap) / RATE
        end = len(audio) / RATE
        toks = result.tokens or []
        for i, tok in enumerate(toks):
            if not tok.phonemes:
                if any(c.isalnum() for c in tok.text):
                    unspoken.append(tok.text)
                continue
            if not any(c.isalnum() for c in tok.text):
                if words:
                    words[-1]["w"] += tok.text  # punctuation joins the previous word
                continue
            # Kokoro leaves the chunk's last spoken token without timestamps;
            # it runs from the previous word's end to the next stamp or chunk end.
            later = [t.start_ts for t in toks[i + 1:] if t.start_ts is not None]
            s = tok.start_ts if tok.start_ts is not None else (
                max(0.0, words[-1]["e"] - offset) if words else 0.0)
            e = tok.end_ts if tok.end_ts is not None else (later[0] if later else end)
            words.append({"w": tok.text, "s": round(offset + s, 3), "e": round(offset + e, 3)})
        chunks.append(audio)
        offset += end
    if not chunks:
        sys.exit(f"voice: Kokoro produced no audio for: {text!r}")
    return np.concatenate(chunks), words, unspoken


def main(inp_path: str, out_path: str) -> None:
    board = yaml.safe_load(Path(inp_path).read_text())["storyboard"]
    beats = [b for s in board["scenes"] for b in s["beats"]]
    audio_dir = Path.cwd().resolve() / "audio"
    audio_dir.mkdir(exist_ok=True)
    pipe = KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M")
    out = []
    for i, beat in enumerate(beats):
        audio, words, unspoken = speak(pipe, beat["narration"])
        pad = TAIL_S if i == len(beats) - 1 else PAUSE_S
        audio = np.concatenate([audio, np.zeros(int(pad * RATE), dtype=audio.dtype)])
        wav = audio_dir / f"{beat['id']}.wav"
        sf.write(wav, audio, RATE)
        out.append({"beat_id": beat["id"], "wav": str(wav),
                    "duration_s": round(len(audio) / RATE, 3), "words": words,
                    "unspoken": unspoken})
    Path(out_path).write_text(yaml.safe_dump({"beats": out}, sort_keys=False))


if __name__ == "__main__":
    main(*sys.argv[1:3])
