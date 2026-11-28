#!/usr/bin/env python3
"""Assemble optional 9:16 SparkEdge intro/outro bumpers around a finished reel.

The main reel's audio is preserved in full. Bumper audio is silent by default;
it is included only with --include-bumper-audio.
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


def probe(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"Media file not found: {path}")
    raw = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)
    ], text=True)
    data = json.loads(raw)
    videos = [s for s in data.get("streams", []) if s.get("codec_type") == "video"]
    audios = [s for s in data.get("streams", []) if s.get("codec_type") == "audio"]
    if not videos:
        raise ValueError(f"No video stream found: {path}")
    video = videos[0]
    width, height = int(video.get("width", 0)), int(video.get("height", 0))
    if width <= 0 or height <= 0:
        raise ValueError(f"Invalid video dimensions: {path}")
    duration = float(data.get("format", {}).get("duration") or video.get("duration") or 0)
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError(f"Invalid media duration: {path}")
    fps_raw = video.get("avg_frame_rate") or video.get("r_frame_rate") or "0/1"
    try:
        fps_num, fps_den = map(int, fps_raw.split("/", 1))
        source_fps = fps_num / fps_den if fps_den else 0.0
    except (TypeError, ValueError):
        source_fps = 0.0
    return {"path": path, "width": width, "height": height, "duration": duration,
            "fps": source_fps, "has_audio": bool(audios), "audio_streams": audios}


def assemble(base: Path, output: Path, intro: Path | None, outro: Path | None,
             include_bumper_audio: bool, width: int, height: int, fps: int,
             ffmpeg_bin: str) -> dict[str, Any]:
    base_meta = probe(base)
    if not base_meta["has_audio"]:
        raise ValueError("Main reel must contain its narration/audio stream")
    if abs(base_meta["width"] / base_meta["height"] - 9 / 16) > 0.02:
        raise ValueError("Main reel must be portrait 9:16 before bumper assembly")
    segments: list[tuple[str, dict[str, Any], bool]] = []
    if intro:
        meta = probe(intro)
        if abs(meta["width"] / meta["height"] - 9 / 16) > 0.01:
            raise ValueError("Intro bumper must be 9:16; square logo assets cannot be used as Shorts bumpers")
        segments.append(("intro", meta, include_bumper_audio and meta["has_audio"]))
    segments.append(("main", base_meta, True))
    if outro:
        meta = probe(outro)
        if abs(meta["width"] / meta["height"] - 9 / 16) > 0.01:
            raise ValueError("Outro bumper must be 9:16; square logo assets cannot be used as Shorts bumpers")
        segments.append(("outro", meta, include_bumper_audio and meta["has_audio"]))

    if not intro and not outro:
        raise ValueError("Select at least one bumper with --intro and/or --outro")

    inputs: list[str] = []
    for _, meta, _ in segments:
        inputs.extend(["-i", str(meta["path"])])

    graph: list[str] = []
    concat_parts: list[str] = []
    for idx, (role, meta, use_audio) in enumerate(segments):
        seg_duration = meta["duration"]
        graph.append(
            f"[{idx}:v:0]fps={fps},scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,format=yuv420p,"
            f"setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration={seg_duration:.6f},"
            f"trim=duration={seg_duration:.6f}[v{idx}]"
        )
        if use_audio:
            graph.append(
                f"[{idx}:a:0]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,"
                f"asetpts=PTS-STARTPTS,apad,atrim=duration={seg_duration:.6f}[a{idx}]"
            )
        else:
            graph.append(
                f"anullsrc=r=48000:cl=stereo,atrim=duration={seg_duration:.6f},"
                f"asetpts=PTS-STARTPTS[a{idx}]"
            )
        concat_parts.extend([f"[v{idx}]", f"[a{idx}]"])
    graph.append("".join(concat_parts) + f"concat=n={len(segments)}:v=1:a=1[outv][outa]")

    output.parent.mkdir(parents=True, exist_ok=True)
    tmp = output.with_name(f".tmp_{output.name}")
    if tmp.exists():
        tmp.unlink()
    cmd = [ffmpeg_bin, "-y", "-v", "error", *inputs, "-filter_complex", ";".join(graph),
           "-map", "[outv]", "-map", "[outa]", "-c:v", "libx264", "-preset", "medium",
           "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
           "-movflags", "+faststart", str(tmp)]
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        final_meta = probe(tmp)
        expected_duration = sum(meta["duration"] for _, meta, _ in segments)
        if abs(final_meta["duration"] - expected_duration) > max(0.25, 2 / fps):
            raise RuntimeError(
                f"Output duration mismatch: expected about {expected_duration:.3f}s, "
                f"got {final_meta['duration']:.3f}s"
            )
        if not final_meta["has_audio"]:
            raise RuntimeError("Final output is missing its audio stream")
        if (final_meta["width"], final_meta["height"]) != (width, height):
            raise RuntimeError("Final output dimensions mismatch")
        if final_meta["duration"] + 0.01 < base_meta["duration"]:
            raise RuntimeError("Final output is shorter than the source reel; narration may have been truncated")
        tmp.replace(output)
    except Exception:
        if tmp.exists():
            tmp.unlink()
        raise
    return {
        "output": str(output),
        "duration_seconds": round(final_meta["duration"], 3),
        "width": final_meta["width"],
        "height": final_meta["height"],
        "bumper_audio_included": include_bumper_audio,
        "segments": [{"role": role, "duration_seconds": round(meta["duration"], 3),
                      "source_has_audio": meta["has_audio"], "audio_used": used}
                     for role, meta, used in segments],
        "main_reel_duration_seconds": round(base_meta["duration"], 3),
        "main_reel_audio_preserved": True,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="Finished narration-led 9:16 MP4")
    parser.add_argument("--out", required=True, type=Path, help="Output MP4 path")
    parser.add_argument("--intro", type=Path, help="Optional approved 9:16 intro MP4")
    parser.add_argument("--outro", type=Path, help="Optional approved 9:16 outro MP4")
    parser.add_argument("--include-bumper-audio", action="store_true",
                        help="Include audio from intro/outro files; default is silence outside the main reel")
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1920)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()
    if not shutil.which(args.ffmpeg) or not shutil.which("ffprobe"):
        print("ERROR: ffmpeg and ffprobe are required", file=sys.stderr)
        return 2
    try:
        result = assemble(args.input, args.out, args.intro, args.outro,
                          args.include_bumper_audio, args.width, args.height, args.fps, args.ffmpeg)
    except Exception as exc:
        print(json.dumps({"status": "error", "error": f"{type(exc).__name__}: {exc}"}, indent=2))
        return 1
    print(json.dumps({"status": "ok", **result}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
