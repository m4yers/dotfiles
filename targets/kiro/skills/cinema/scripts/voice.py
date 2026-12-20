# /// script
# requires-python = ">=3.11,<3.12"
# dependencies = [
#   "kokoro>=0.9.4",
#   "soundfile",
#   "torch<2.16",  # 2.16 drops torch.jit.script, which spacy-curated-transformers (via misaki) calls on import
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
       voice.py --check <storyboard.json>    list words Kokoro cannot say
       voice.py --phonemes <text>            phonemes for a markup fix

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
REPO = "hexgrad/Kokoro-82M"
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
    "Fasma": "fˈæzmə",
    "json": "ʤˈAsᵊn",
    "Json": "ʤˈAsᵊn",
    "tuple": "tˈupᵊl",
    "serializer": "sˈɪɹiəlˌIzəɹ",
    "serializer's": "sˈɪɹiəlˌIzəɹz",
    "Gerrit": "ʤˈɛɹɪt",
    "Postgres": "pˈOst ɡɹˈɛs",
    "varbyte": "vˈɑɹ bˈIt",
    "bitmask": "bˈɪt mˈæsk",
    "codegen": "kˈOd ʤˈɛn",
}
# Longest first, so "serializer's" wins over its prefix "serializer".
PRONOUNCE_RE = re.compile(r"\b(" + "|".join(sorted(PRONUNCIATIONS, key=len, reverse=True))
                          + r")\b")


def pronounce(text: str) -> str:
    return PRONOUNCE_RE.sub(lambda m: f"[{m[1]}](/{PRONUNCIATIONS[m[1]]}/)", text)


def skipped(tok) -> bool:
    """A word Kokoro has no phonemes for, so it voices nothing."""
    return not tok.phonemes and any(c.isalnum() for c in tok.text)


def check(board_path: str) -> int:
    board = yaml.safe_load(Path(board_path).read_text())  # JSON is YAML
    g2p = KPipeline(lang_code="a", repo_id=REPO, model=False).g2p
    found = [(b["id"], t.text) for s in board["scenes"] for b in s["beats"]
             for t in g2p(pronounce(b["narration"]))[1] if skipped(t)]
    for beat_id, word in found:
        print(f"{beat_id}: Kokoro cannot say {word!r}")
    if found:
        print("Fix each in the narration as [word](/phonemes/), with phonemes from "
              "`voice.py --phonemes '<respelling>'`, and suggest the operator adds "
              "the word to PRONUNCIATIONS in scripts/voice.py.")
    return 1 if found else 0


def phonemes(text: str) -> str:
    ps, tokens = KPipeline(lang_code="a", repo_id=REPO, model=False).g2p(text)
    bad = [t.text for t in tokens if skipped(t)]
    if bad:
        sys.exit(f"voice: Kokoro cannot say {bad} either; try another respelling")
    return ps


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
                if skipped(tok):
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
    pipe = KPipeline(lang_code="a", repo_id=REPO)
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
    if sys.argv[1] == "--check":
        sys.exit(check(sys.argv[2]))
    elif sys.argv[1] == "--phonemes":
        print(phonemes(sys.argv[2]))
    else:
        main(*sys.argv[1:3])
