#!/usr/bin/env python3
"""Offline procedural SFX + narration/music mixer for SparkEdge Studio.

Project inputs:
  project/audio/narration.wav (required)
  project/audio/sfx_cues.json (optional; duration + cues)
  project/audio/music.wav or .mp3 (optional; user-supplied/licensed)

Cue example: {"duration": 12, "cues": [{"t": 1.2, "type": "whoosh", "gain": 0.55}]}
No downloads, bundled samples, or external Python packages beyond NumPy/SciPy.
"""
from __future__ import annotations
import argparse, json, math, shutil, subprocess, sys
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 48000


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(f"Command failed: {' '.join(map(str, cmd))}\n{p.stderr[-2000:]}")
    return p


def probe_duration(path: Path) -> float:
    p = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)])
    return float(p.stdout.strip())


def lowpass(x, hz):
    return signal.sosfilt(signal.butter(2, hz, fs=SR, output="sos"), x)


def bandpass(x, lo, hi):
    return signal.sosfilt(signal.butter(2, [lo, hi], btype="bandpass", fs=SR, output="sos"), x)


def env(n, attack=0.008, decay=5.0):
    if n <= 0: return np.zeros(0)
    t = np.arange(n) / SR
    a = max(1, int(attack * SR))
    e = np.exp(-t * decay)
    e[:min(a, n)] *= np.linspace(0, 1, min(a, n))
    return e


def tone_sweep(f0, f1, dur, decay=5.0):
    n = max(1, int(dur * SR)); t = np.arange(n) / SR
    f = np.linspace(f0, f1, n)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, .004, decay)


def noise(dur, seed):
    return np.random.default_rng(seed).standard_normal(max(1, int(dur * SR)))


def make_sfx(kind, dur, seed):
    dur = float(np.clip(dur, .04, 8.0)); n = max(1, int(dur * SR)); t = np.arange(n) / SR
    if kind == "whoosh":
        x = bandpass(noise(dur, seed), 250, 6500) * np.sin(np.linspace(0, np.pi, n)) ** 1.5
    elif kind == "impact":
        x = tone_sweep(95, 38, dur, 3.5) + bandpass(noise(dur, seed), 100, 2200) * np.exp(-t * 14) * .3
    elif kind == "heartbeat":
        x = np.zeros(n)
        for at, f, amp in ((.02, 62, 1), (.25, 54, .72)):
            i = int(at * SR)
            if i < n:
                m = min(n-i, int(.20*SR)); x[i:i+m] += tone_sweep(f, f*.55, m/SR, 24) * amp
    elif kind == "tick":
        x = bandpass(noise(dur, seed), 1800, 9000) * np.exp(-t * 55)
    elif kind == "riser":
        x = bandpass(noise(dur, seed), 200, 7000) * np.linspace(0, 1, n) ** 2
        x += tone_sweep(70, 260, dur, .25) * np.linspace(0, 1, n) * .25
    elif kind == "pulse":
        x = np.sin(2*np.pi*(65 + 25*np.sin(2*np.pi*1.2*t))*t) * (.55 + .45*np.sin(2*np.pi*2*t)**2)
    elif kind == "shimmer":
        x = np.zeros(n)
        for j, f in enumerate((880, 1175, 1397, 1760)):
            i = int(j * dur / 4 * SR); m = min(int(.32*SR), n-i)
            if m > 0: x[i:i+m] += np.sin(2*np.pi*f*np.arange(m)/SR)*np.exp(-np.arange(m)/SR*8)*.22
    elif kind == "pop":
        x = tone_sweep(520, 150, dur, 22)
    elif kind in {"paper", "page_turn"}:
        # Procedural paper rustle/page turn: filtered broadband texture with a soft sweep.
        raw = bandpass(noise(dur, seed), 900, 9000)
        curve = np.sin(np.linspace(0, np.pi, n)) ** (0.7 if kind == "page_turn" else 1.2)
        crackle = bandpass(noise(dur, seed + 31), 2600, 10000) * np.exp(-t * 7.5) * 0.18
        x = raw * curve + crackle
    elif kind in {"object_place", "soft_place"}:
        # Soft tabletop placement: short low-mid impact plus a muted contact texture.
        body = tone_sweep(125, 48, min(dur, 0.42), 13)
        body = np.pad(body, (0, max(0, n - len(body))))[:n]
        contact = bandpass(noise(dur, seed), 180, 1500) * np.exp(-t * 18) * 0.22
        x = body + contact
    elif kind == "footstep":
        body = tone_sweep(88, 35, min(dur, 0.30), 18)
        body = np.pad(body, (0, max(0, n - len(body))))[:n]
        grit = bandpass(noise(dur, seed), 350, 2400) * np.exp(-t * 16) * 0.16
        x = body + grit
    elif kind == "door_creak":
        x = tone_sweep(420, 180, dur, 2.8) * 0.55 + bandpass(noise(dur, seed), 500, 2600) * np.sin(np.linspace(0, np.pi, n))
    else:
        raise ValueError(f"Unsupported SFX cue type: {kind}")
    x = np.asarray(x, dtype=np.float64)
    peak = np.max(np.abs(x)) if x.size else 0
    return (x / peak * .65) if peak > 1e-10 else x


def make_sfx_track(cues, duration, out):
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError(f"Invalid SFX track duration: {duration!r}")
    n = int(math.ceil(duration * SR)); mix = np.zeros((n, 2), dtype=np.float64)
    for idx, cue in enumerate(cues):
        if not isinstance(cue, dict):
            raise ValueError(f"SFX cue {idx} must be an object")
        try:
            at = float(cue.get("t", 0))
            dur = float(cue.get("dur", .55))
            gain = float(cue.get("gain", .35))
            pan = float(cue.get("pan", 0))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"SFX cue {idx} has an invalid numeric field: {cue}") from exc
        if not all(math.isfinite(value) for value in (at, dur, gain, pan)):
            raise ValueError(f"SFX cue {idx} contains a non-finite numeric field: {cue}")
        if dur <= 0 or gain < 0 or gain > 4 or not -1 <= pan <= 1:
            raise ValueError(f"SFX cue {idx} has out-of-range duration/gain/pan: {cue}")
        typ = str(cue.get("type", ""))
        if at < 0 or at >= duration: continue
        x = make_sfx(typ, dur, 1700 + idx)
        start = int(at * SR); length = min(len(x), n-start)
        if length <= 0: continue
        x = x[:length] * gain
        mix[start:start+length, 0] += x * math.sqrt((1-pan)/2)*math.sqrt(2)
        mix[start:start+length, 1] += x * math.sqrt((1+pan)/2)*math.sqrt(2)
    peak = float(np.max(np.abs(mix))) if mix.size else 0
    if peak > .89: mix *= .89 / peak
    out.parent.mkdir(parents=True, exist_ok=True)
    wavfile.write(out, SR, np.int16(np.clip(mix, -1, 1)*32767))


def narration_master_duration(voice_duration: float, declared_duration: float | None = None) -> float:
    """Return the measured narration duration; cue metadata can never extend it."""
    if not math.isfinite(voice_duration) or voice_duration <= 0:
        raise ValueError(f"Invalid narration duration: {voice_duration!r}")
    if declared_duration is not None and (not math.isfinite(declared_duration) or declared_duration < 0):
        raise ValueError(f"Invalid declared cue duration: {declared_duration!r}")
    return float(voice_duration)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--music", default=None, help="Optional user-owned/licensed audio file")
    ap.add_argument("--music-db", type=float, default=-24)
    ap.add_argument("--sfx-db", type=float, default=-5)
    ap.add_argument("--out", default="audio/mix.wav")
    a = ap.parse_args(); project = Path(a.project).resolve()
    voice = project / "audio/narration.wav"
    if not voice.is_file(): raise SystemExit(f"Missing narration: {voice}")
    voice_dur = probe_duration(voice)
    cue_path = project / "audio/sfx_cues.json"
    cues = []
    duration = voice_dur
    if cue_path.is_file():
        data = json.loads(cue_path.read_text(encoding="utf-8"))
        cues = data.get("cues", [])
        if not isinstance(cues, list): raise SystemExit("sfx_cues.json: 'cues' must be a list")
        declared = float(data.get("duration", voice_dur))
        # Narration is the sole duration master. Longer cue metadata is ignored;
        # individual SFX are clipped by make_sfx_track to the narration boundary.
        duration = narration_master_duration(voice_dur, declared)
    sfx = project / "audio/sfx.wav"
    make_sfx_track(cues, duration, sfx)
    out = (project / a.out).resolve(); out.parent.mkdir(parents=True, exist_ok=True)
    inputs = ["-i", str(voice), "-i", str(sfx)]
    graph = "[0:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{:.6f},asplit=2[v][vk];[1:a]volume={}dB[s];".format(duration, a.sfx_db)
    labels = ["[v]", "[s]"]
    # Music is opt-in: never pick up a stale project/audio/music.wav implicitly.
    music = None
    if a.music:
        music = Path(a.music)
        if not music.is_absolute():
            music = project / music
        music = music.resolve()
        if not music.is_file():
            raise FileNotFoundError(f"Requested music file not found: {music}")
    if music is not None:
        inputs += ["-i", str(music)]
        graph += f"[2:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{duration:.6f},apad,volume={a.music_db}dB[m];[m][vk]sidechaincompress=threshold=0.025:ratio=4:attack=35:release=550[md];"
        labels.append("[md]")
    else:
        graph += "[vk]anullsink;"
    graph += "".join(labels) + f"amix=inputs={len(labels)}:duration=longest:normalize=0,alimiter=limit=0.89:level=disabled,aresample=48000[out]"
    run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", graph, "-map", "[out]", "-t", f"{duration:.6f}", "-c:a", "pcm_s16le", str(out)])
    actual = probe_duration(out)
    if actual + .05 < voice_dur: raise RuntimeError(f"Output shorter than narration ({actual:.3f}s < {voice_dur:.3f}s)")
    print(json.dumps({"status":"ok", "duration_seconds":round(actual,3), "narration_seconds":round(voice_dur,3), "sfx_count":len(cues), "music_used":bool(music is not None and music.is_file()), "output":str(out)}, indent=2))

if __name__ == "__main__":
    try: main()
    except Exception as exc:
        print(f"AUDIO ENGINE ERROR: {exc}", file=sys.stderr); sys.exit(1)

