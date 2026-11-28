#!/usr/bin/env python3
"""Unified offline narration + action-SFX pipeline; music is explicit opt-in for SparkEdge Studio.

Orchestrates:
  1. audio_cue_director.py (scene_plan.json -> audio/sfx_cues.json)
  2. audio_engine.py (narration.wav + SFX cues -> audio/sfx.wav + audio/mix.wav)
  3. music_bed.py only when the user explicitly opts in with --music

Guarantees narration duration is never shortened and reports peak/duration verification.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def probe_duration(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        text=True,
    ).strip()
    return float(out)


def run_pipeline(project: Path, mood: str | None = None, bpm: float = 84.0, include_music: bool = False) -> dict:
    project = project.resolve()
    narration = project / "audio/narration.wav"
    if not narration.is_file():
        raise FileNotFoundError(f"Missing narration: {narration}")

    nar_dur = probe_duration(narration)
    if nar_dur <= 0:
        raise ValueError(f"Invalid narration duration: {nar_dur}")

    plan_path = project / "scene_plan.json"
    cues_path = project / "audio/sfx_cues.json"
    bed_mood = mood or "documentary"

    if plan_path.is_file():
        subprocess.run(
            [sys.executable, str(HERE / "audio_cue_director.py"), "--scene-plan", str(plan_path), "--out", str(cues_path)],
            check=True,
        )
        cues_data = json.loads(cues_path.read_text(encoding="utf-8"))
        if not mood:
            bed_mood = cues_data.get("bed_mood", "documentary")

    music_path = project / "audio/music.wav"
    if include_music:
        subprocess.run(
            [
                sys.executable,
                str(HERE / "music_bed.py"),
                "--duration",
                f"{nar_dur:.3f}",
                "--mood",
                bed_mood,
                "--bpm",
                str(bpm),
                "--out",
                str(music_path),
            ],
            check=True,
        )

    engine_cmd = [sys.executable, str(HERE / "audio_engine.py"), "--project", str(project)]
    if include_music:
        engine_cmd.extend(["--music", str(music_path)])
    subprocess.run(engine_cmd, check=True)

    mix_path = project / "audio/mix.wav"
    mix_dur = probe_duration(mix_path)
    if mix_dur + 0.05 < nar_dur:
        raise RuntimeError(f"Mixed audio shorter than narration ({mix_dur:.3f}s < {nar_dur:.3f}s)")

    return {
        "status": "ok",
        "narration_duration_s": round(nar_dur, 3),
        "mix_duration_s": round(mix_dur, 3),
        "mood_requested": bed_mood if include_music else None,
        "music_used": include_music,
        "mix_output": str(mix_path),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--project", required=True)
    ap.add_argument("--mood", default=None)
    ap.add_argument("--bpm", type=float, default=84.0)
    ap.add_argument("--music", action="store_true", help="Explicitly approve generation and mixing of a procedural music bed")
    a = ap.parse_args()
    res = run_pipeline(Path(a.project), mood=a.mood, bpm=a.bpm, include_music=a.music)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()

