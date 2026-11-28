#!/usr/bin/env python3
"""Offline procedural background-music bed generator for SparkEdge Studio.

Creates original, sample-free stereo WAV music using NumPy/SciPy only.
Primary moods: calm, tension, documentary, inspiring.
Supported fallback aliases: playful -> inspiring, mystery -> tension.
This is an underscore bed, not a substitute for licensed commercial music.
"""
from __future__ import annotations
import argparse, json, math, sys
from pathlib import Path
import numpy as np
from scipy.io import wavfile

SR = 48000
SCALES = {
    "calm": ([0, 2, 4, 7, 9], [48, 53, 55, 57], 76),
    "tension": ([0, 1, 3, 6, 7, 10], [45, 46, 48, 51], 70),
    "documentary": ([0, 2, 4, 5, 7, 9, 10], [45, 50, 52, 55], 74),
    "inspiring": ([0, 2, 4, 7, 9], [48, 52, 55, 57], 79),
}
MOOD_FALLBACKS = {
    "playful": "inspiring",
    "mystery": "tension",
}


def resolve_mood(mood: str) -> str:
    m = str(mood).strip().lower()
    if m in SCALES:
        return m
    if m in MOOD_FALLBACKS:
        return MOOD_FALLBACKS[m]
    raise ValueError(f"unsupported mood: {mood}")


def midi_hz(note: float) -> float:
    return 440.0 * (2.0 ** ((note - 69.0) / 12.0))


def generate(duration: float, mood: str, seed: int, bpm: float) -> np.ndarray:
    if not math.isfinite(duration) or duration <= 0 or duration > 3600:
        raise ValueError("duration must be >0 and <=3600 seconds")
    resolved = resolve_mood(mood)
    if not 45 <= bpm <= 160:
        raise ValueError("bpm must be between 45 and 160")
    rng = np.random.default_rng(seed)
    n = int(round(duration * SR))
    t = np.arange(n, dtype=np.float64) / SR
    scale, roots, top = SCALES[resolved]
    beat = 60.0 / bpm
    bar = beat * 4
    out = np.zeros((n, 2), dtype=np.float64)

    for bar_i, start in enumerate(np.arange(0, duration, bar)):
        root = roots[bar_i % len(roots)]
        end = min(duration, start + bar * 1.7)
        i0, i1 = int(start * SR), min(n, int(end * SR))
        if i1 <= i0:
            continue
        tt = t[i0:i1] - start
        chord = [root, root + (3 if resolved == "tension" else 4), root + 7, root + 12]
        pad = np.zeros(i1 - i0)
        for j, note in enumerate(chord):
            f = midi_hz(note)
            phase = rng.uniform(0, 2 * np.pi)
            vibrato = np.sin(2 * np.pi * 0.12 * tt + phase) * 0.0015
            wave = np.sin(2 * np.pi * f * tt * (1 + vibrato) + phase)
            wave += 0.22 * np.sin(2 * np.pi * (f * 2.003) * tt + phase * 0.7)
            pad += wave * (0.19 if j == 0 else 0.105) / (1 + j * 0.35)
        fade = np.minimum(1, tt / 1.2) * np.minimum(1, np.maximum(0, (end - start - tt) / 1.0))
        pad *= fade
        out[i0:i1, 0] += pad * 0.52
        out[i0:i1, 1] += pad * 0.48

    step = beat * (2 if resolved in ("calm", "documentary") else 1)
    note_idx = 0
    for start in np.arange(0, duration, step):
        if rng.random() > (0.48 if resolved == "tension" else 0.34):
            note_idx += 1
            continue
        note = top + scale[int(rng.integers(0, len(scale)))]
        f = midi_hz(note)
        length = min(step * (1.5 if resolved == "calm" else 0.9), duration - start)
        i0, i1 = int(start * SR), min(n, int((start + length) * SR))
        if i1 <= i0:
            continue
        tt = np.arange(i1 - i0) / SR
        attack = np.minimum(1, tt / 0.025)
        decay = np.exp(-tt * (3.0 if resolved == "calm" else 5.5))
        tone = (np.sin(2 * np.pi * f * tt) + 0.18 * np.sin(2 * np.pi * f * 2 * tt)) * attack * decay
        pan = math.sin(note_idx * 0.83) * 0.32
        out[i0:i1, 0] += tone * 0.10 * math.sqrt(1 - pan)
        out[i0:i1, 1] += tone * 0.10 * math.sqrt(1 + pan)
        note_idx += 1

    if resolved in ("tension", "documentary", "inspiring"):
        pulse_step = beat / 2 if resolved == "tension" else beat
        for start in np.arange(0, duration, pulse_step):
            length = min(0.16 if resolved == "tension" else 0.10, duration - start)
            i0, i1 = int(start * SR), min(n, int((start + length) * SR))
            if i1 <= i0:
                continue
            tt = np.arange(i1 - i0) / SR
            freq = 52 if resolved == "tension" else 68
            pulse = np.sin(2 * np.pi * freq * tt) * np.exp(-tt * 24)
            amp = 0.045 if resolved == "tension" else 0.025
            out[i0:i1, 0] += pulse * amp
            out[i0:i1, 1] += pulse * amp

    fade_n = min(int(1.5 * SR), n // 2)
    if fade_n:
        fade = np.linspace(0, 1, fade_n)
        out[:fade_n] *= fade[:, None]
        out[-fade_n:] *= fade[::-1, None]
    peak = float(np.max(np.abs(out))) if out.size else 0
    if peak > 0:
        out *= min(0.72 / peak, 1.0)
    return np.clip(out, -0.95, 0.95)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--duration', type=float, required=True, help='seconds; use narration duration')
    p.add_argument('--mood', choices=sorted(list(SCALES) + list(MOOD_FALLBACKS)), default='documentary')
    p.add_argument('--bpm', type=float, default=84)
    p.add_argument('--seed', type=int, default=2026)
    p.add_argument('--out', required=True, help='output WAV path')
    a = p.parse_args()
    resolved = resolve_mood(a.mood)
    audio = generate(a.duration, a.mood, a.seed, a.bpm)
    out = Path(a.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    wavfile.write(out, SR, np.int16(audio * 32767))
    report = {
        'status': 'ok',
        'mood': a.mood,
        'resolved_mood': resolved,
        'duration_seconds': round(len(audio) / SR, 3),
        'sample_rate': SR,
        'channels': 2,
        'peak': round(float(np.max(np.abs(audio))), 4),
        'output': str(out),
        'seed': a.seed,
    }
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print(f'MUSIC BED ERROR: {e}', file=sys.stderr)
        sys.exit(1)

