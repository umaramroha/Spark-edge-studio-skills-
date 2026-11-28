#!/usr/bin/env python3
"""Probe the four current SparkEdge branding motion assets with ffprobe.

This is metadata validation only; it does not visually approve an asset or
render/alter any media.
"""
from __future__ import annotations

import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "assets" / "branding"
ASSETS = {
    "Sparkedge logo 1 . 1 video.mp4": "1:1",
    "Spark edge GIF.gif": "1:1",
    "intro for shorts.mp4": "9:16",
    "outro for Shorts.mp4": "9:16",
}


def probe(path: Path) -> dict:
    command = [
        "ffprobe", "-v", "error", "-show_entries",
        "format=duration,format_name:stream=index,codec_type,codec_name,width,height,pix_fmt,avg_frame_rate,r_frame_rate,duration,nb_frames,channels,sample_rate",
        "-of", "json", str(path),
    ]
    completed = subprocess.run(command, check=True, capture_output=True, text=True)
    data = json.loads(completed.stdout)
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = [s for s in streams if s.get("codec_type") == "audio"]
    if not video:
        raise ValueError("No video stream found")
    width, height = int(video["width"]), int(video["height"])
    if width <= 0 or height <= 0:
        raise ValueError("Invalid video dimensions")
    duration = float(data.get("format", {}).get("duration") or video.get("duration") or 0)
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("Invalid or missing duration")
    return {
        "file": path.name,
        "size_bytes": path.stat().st_size,
        "format_name": data.get("format", {}).get("format_name"),
        "duration_seconds": round(duration, 3),
        "width": width,
        "height": height,
        "aspect_ratio": round(width / height, 6),
        "codec": video.get("codec_name"),
        "pixel_format": video.get("pix_fmt"),
        "avg_frame_rate": video.get("avg_frame_rate"),
        "r_frame_rate": video.get("r_frame_rate"),
        "frame_count": video.get("nb_frames"),
        "has_audio": bool(audio),
        "audio_streams": audio,
    }


def main() -> int:
    if not shutil.which("ffprobe"):
        print("ERROR: ffprobe is not installed", file=sys.stderr)
        return 2
    report = []
    errors = []
    for filename, expected in ASSETS.items():
        path = ROOT / filename
        if not path.is_file():
            errors.append(f"Missing approved asset: {filename}")
            continue
        try:
            item = probe(path)
            expected_ratio = 1.0 if expected == "1:1" else 9 / 16
            item["user_supplied_aspect_ratio"] = expected
            item["aspect_ratio_matches"] = abs(item["aspect_ratio"] - expected_ratio) <= 0.01
            if not item["aspect_ratio_matches"]:
                errors.append(
                    f"{filename}: expected {expected}, got {item['width']}x{item['height']} "
                    f"({item['aspect_ratio']})"
                )
            report.append(item)
        except (subprocess.CalledProcessError, ValueError, KeyError, json.JSONDecodeError) as exc:
            errors.append(f"{filename}: {type(exc).__name__}: {exc}")
    print(json.dumps({"assets": report, "errors": errors}, ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
