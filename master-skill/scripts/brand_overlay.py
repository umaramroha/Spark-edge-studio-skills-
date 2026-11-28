#!/usr/bin/env python3
"""Apply optional SparkEdge watermark/animation overlays without changing narration audio."""
from __future__ import annotations

import argparse
import json
import math
import subprocess
from pathlib import Path
from typing import Any


def probe_video(path: Path) -> dict[str, Any]:
    raw = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries",
        "format=duration:stream=codec_type,codec_name,width,height,duration",
        "-of", "json", str(path),
    ], text=True)
    data = json.loads(raw)
    video = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    if not video:
        raise ValueError(f"No video stream found: {path}")
    audio = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None)
    duration = float(video.get("duration") or data.get("format", {}).get("duration") or 0)
    if duration <= 0:
        raise ValueError(f"Could not determine video duration: {path}")
    return {
        "duration": duration,
        "width": int(video.get("width") or 0),
        "height": int(video.get("height") or 0),
        "video_codec": video.get("codec_name"),
        "audio_codec": audio.get("codec_name") if audio else None,
    }


def resolve(project: Path, value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else project / path


def finite_config_number(value: Any, field: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} must be a finite number") from exc
    if not math.isfinite(number):
        raise ValueError(f"{field} must be a finite number")
    return number


def position_expr(position: str, margin: int) -> tuple[str, str]:
    positions = {
        "top-left": (str(margin), str(margin)),
        "top-right": (f"W-w-{margin}", str(margin)),
        "bottom-left": (str(margin), f"H-h-{margin}"),
        "bottom-right": (f"W-w-{margin}", f"H-h-{margin}"),
        "center": ("(W-w)/2", "(H-h)/2"),
    }
    if position not in positions:
        raise ValueError(f"Unsupported brand overlay position: {position}")
    return positions[position]


def apply_branding(project: Path, input_video: Path, output_video: Path, config_path: Path) -> dict[str, Any]:
    project = project.resolve()
    input_video = input_video.resolve()
    output_video = output_video.resolve()
    config_path = config_path if config_path.is_absolute() else project / config_path
    if not input_video.is_file():
        raise FileNotFoundError(f"Input video not found: {input_video}")
    if not config_path.is_file():
        return {"status": "skipped", "reason": "brand_config.json not found", "output": str(input_video)}

    config = json.loads(config_path.read_text(encoding="utf-8"))
    if not isinstance(config, dict):
        raise ValueError("brand_config.json must contain a JSON object")
    watermark = config.get("watermark")
    if watermark is not None and not isinstance(watermark, dict):
        raise ValueError("brand_config.json watermark must be an object or null")
    animations = config.get("animations")
    if animations is None:
        legacy_animation = config.get("animation")
        animations = [legacy_animation] if legacy_animation else []
    if not isinstance(animations, list):
        raise ValueError("brand_config.json animations must be a list")
    if not watermark and not animations:
        return {"status": "skipped", "reason": "No enabled brand overlays", "output": str(input_video)}

    base = probe_video(input_video)
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(input_video)]
    graph: list[str] = []
    previous = "0:v"
    next_input = 1

    if watermark:
        source = resolve(project, str(watermark["file"]))
        if not source.is_file():
            raise FileNotFoundError(f"Watermark asset not found: {source}")
        height = int(watermark.get("height", 96))
        opacity = float(watermark.get("opacity", 0.78))
        margin = int(watermark.get("margin", 48))
        if height < 16 or height > base["height"] // 2 or not 0.0 <= opacity <= 1.0 or margin < 0 or margin >= base["width"] // 2:
            raise ValueError("Invalid watermark height/opacity/margin")
        x, y = position_expr(str(watermark.get("position", "bottom-right")), margin)
        cmd.extend(["-loop", "1", "-i", str(source)])
        max_width = max(1, base["width"] - 2 * margin)
        graph.append(f"[{next_input}:v]format=rgba,scale={max_width}:{height}:force_original_aspect_ratio=decrease,colorchannelmixer=aa={opacity:.3f}[watermark]")
        out = "brandv0"
        graph.append(f"[{previous}][watermark]overlay=x={x}:y={y}:eof_action=pass:shortest=0[{out}]")
        previous = out
        next_input += 1

    for animation_index, animation in enumerate(animations):
        if not isinstance(animation, dict):
            raise ValueError(f"Animation entry {animation_index} must be an object")
        if not bool(animation.get("approved", False)):
            raise ValueError(f"Animation overlay {animation_index} must be explicitly approved in brand_config.json")
        source = resolve(project, str(animation["file"]))
        if not source.is_file():
            raise FileNotFoundError(f"Brand animation asset not found: {source}")
        start = finite_config_number(animation.get("start", 0.0), f"animation[{animation_index}].start")
        end = finite_config_number(animation.get("end", min(2.0, base["duration"])), f"animation[{animation_index}].end")
        height = int(animation.get("height", min(480, base["height"] // 3)))
        margin = int(animation.get("margin", 0))
        if start < 0 or end <= start or end > base["duration"]:
            raise ValueError(f"Brand animation {animation_index} start/end must fit within the base video")
        if height < 16 or height > base["height"] or margin < 0 or margin >= base["width"] // 2:
            raise ValueError(f"Invalid brand animation {animation_index} height/margin")
        x, y = position_expr(str(animation.get("position", "center")), margin)
        cmd.extend(["-stream_loop", "-1", "-i", str(source)])
        animation_label = f"brandanim{animation_index}"
        max_width = max(1, base["width"] - 2 * margin)
        graph.append(f"[{next_input}:v]setpts=PTS-STARTPTS,scale={max_width}:{height}:force_original_aspect_ratio=decrease,format=rgba[{animation_label}]")
        out = f"brandv{next_input}"
        graph.append(f"[{previous}][{animation_label}]overlay=x={x}:y={y}:eof_action=pass:shortest=0:enable='between(t,{start:.3f},{end:.3f})'[{out}]")
        previous = out
        next_input += 1

    graph.append(f"[{previous}]format=yuv420p[vout]")
    output_video.parent.mkdir(parents=True, exist_ok=True)
    temp_output = output_video.with_name(f".tmp_{output_video.name}")
    if temp_output.exists():
        temp_output.unlink()
    cmd.extend([
        "-filter_complex", ";".join(graph),
        "-map", "[vout]", "-map", "0:a?",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "copy", "-map_metadata", "0", "-movflags", "+faststart",
        str(temp_output),
    ])
    try:
        subprocess.run(cmd, check=True, capture_output=True)
        result = probe_video(temp_output)
        if abs(result["duration"] - base["duration"]) > 0.12:
            raise RuntimeError(f"Brand overlay changed video duration: {base['duration']:.3f}s -> {result['duration']:.3f}s")
        if result["width"] != base["width"] or result["height"] != base["height"]:
            raise RuntimeError("Brand overlay changed output resolution")
        if result["audio_codec"] != base["audio_codec"]:
            raise RuntimeError("Brand overlay changed audio codec")
        temp_output.replace(output_video)
    except Exception:
        if temp_output.exists():
            temp_output.unlink()
        raise
    return {
        "status": "ok",
        "output": str(output_video),
        "duration_seconds": round(result["duration"], 4),
        "watermark_applied": bool(watermark),
        "animation_applied": bool(animations),
        "animation_count": len(animations),
        "audio_codec": result["audio_codec"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, type=Path)
    parser.add_argument("--input", default="out/final.mp4")
    parser.add_argument("--out", default="out/final_branded.mp4")
    parser.add_argument("--config", default="brand_config.json")
    args = parser.parse_args()
    project = args.project.resolve()
    result = apply_branding(project, resolve(project, args.input), resolve(project, args.out), Path(args.config))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
