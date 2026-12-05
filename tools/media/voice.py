"""Whether a take is sung in a woman's or a man's voice (arch §10.5, v0.58): a check the media skill
runs on each YuE2 take whose style asks for one. YuE2 takes the voice from the style ("warm female
vocal") but also from the register it's asked to sing in, and it sings an octave below the ABC it's
given, so a woman's voice needs the line written an octave up (`media: {vocal_octave: 1}`); without
it, a style asking for a woman's voice was still sung by a man (River Walk, Dec 3, 2026).

    <engine python> voice.py VOCALS.flac OUT.json MODEL REVISION [RANGES]

RANGES (a duet's voice, v0.58): a JSON list of [start, end] seconds; only those parts are scored.

Runs in the YuE2 engine's environment (transformers, torch); the model, a wav2vec2 classifier of
speakers' voices, is downloaded once into $HF_HOME. Writes {"female": share, "male": share}: the
mean of its scores over the take's 4-second stretches with a voice in them.
"""
import json
import sys

import numpy as np
import soundfile as sf
import torch
from scipy.signal import resample_poly
from transformers import pipeline


def main(wav: str, out: str, model: str, revision: str, ranges: str = "") -> int:
    clf = pipeline("audio-classification", model=model, revision=revision, device=0 if torch.cuda.is_available() else -1)
    y, sr = sf.read(wav, always_2d=True)
    y = resample_poly(y.mean(axis=1), 16000, sr).astype(np.float32)
    if ranges:
        y = np.concatenate([y[int(a * 16000):int(b * 16000)] for a, b in json.loads(ranges)] or [y[:0]])
    w, scores = 16000 * 4, {}
    for i in range(0, max(1, len(y) - w + 1), w):
        seg = y[i:i + w]
        if float(np.sqrt((seg ** 2).mean())) < 0.01:      # no voice here
            continue
        for r in clf(seg, top_k=2):
            scores.setdefault(r["label"].lower(), []).append(float(r["score"]))
    result = {k: round(float(np.mean(v)), 3) for k, v in scores.items()}
    with open(out, "w") as f:
        json.dump(result, f)
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:6]))
