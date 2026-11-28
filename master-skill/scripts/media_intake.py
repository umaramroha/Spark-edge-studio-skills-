#!/usr/bin/env python3
"""Inventory user-supplied video/images and build a labeled contact sheet.

This helper never edits source media. It uses ffprobe/ffmpeg for video metadata
and representative frame extraction, and Pillow for image metadata/thumbnails.
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageOps

VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi", ".gif"}
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
TILE_W, TILE_H = 360, 240
LABEL_H = 42
COLS = 3


def probe_video(path: Path) -> dict[str, Any]:
    # GIF duration is not consistently exposed by ffprobe; inspect frame timing with Pillow.
    if path.suffix.lower() == ".gif":
        with Image.open(path) as gif:
            width, height = gif.size
            frame_count = int(getattr(gif, "n_frames", 1))
            total_ms = 0
            for frame_index in range(frame_count):
                gif.seek(frame_index)
                total_ms += int(gif.info.get("duration", 100) or 100)
        duration = total_ms / 1000.0
        if duration <= 0:
            raise ValueError("Could not determine a positive GIF duration")
        return {
            "duration_seconds": round(duration, 4),
            "width": int(width),
            "height": int(height),
            "codec": "gif",
            "frame_rate": round(frame_count / duration, 4),
            "frame_count": frame_count,
        }
    raw = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries",
        "format=duration:stream=codec_type,codec_name,width,height,duration,avg_frame_rate",
        "-of", "json", str(path),
    ], text=True)
    data = json.loads(raw)
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    if not video:
        raise ValueError("No video stream found")
    duration = float(video.get("duration") or data.get("format", {}).get("duration") or 0)
    if duration <= 0:
        raise ValueError("Could not determine a positive video duration")
    return {
        "duration_seconds": round(duration, 4),
        "width": int(video.get("width") or 0),
        "height": int(video.get("height") or 0),
        "codec": video.get("codec_name"),
        "frame_rate": video.get("avg_frame_rate"),
    }


def sample_times(duration: float, count: int) -> list[float]:
    if count <= 1:
        return [0.0]
    return [round(duration * (i + 1) / (count + 1), 3) for i in range(count)]


def extract_frame(source: Path, timestamp: float, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    if source.suffix.lower() == ".gif":
        # Seek animated GIFs by decoded frame timing; ffmpeg input seeking near the
        # final GIF frame can return EOF even when the timestamp is valid.
        with Image.open(source) as gif:
            elapsed = 0.0
            chosen = 0
            for frame_index in range(int(getattr(gif, "n_frames", 1))):
                gif.seek(frame_index)
                frame_duration = max(1, int(gif.info.get("duration", 100) or 100)) / 1000.0
                chosen = frame_index
                if timestamp < elapsed + frame_duration:
                    break
                elapsed += frame_duration
            gif.seek(chosen)
            frame = gif.convert("RGB")
            frame.thumbnail((320, 180), Image.Resampling.LANCZOS)
            canvas = Image.new("RGB", (320, 180), (0, 0, 0))
            canvas.paste(frame, ((320 - frame.width) // 2, (180 - frame.height) // 2))
            canvas.save(output, quality=88)
        return
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-ss", f"{timestamp:.3f}",
        "-i", str(source), "-frames:v", "1",
        "-vf", "scale=320:180:force_original_aspect_ratio=decrease,pad=320:180:(ow-iw)/2:(oh-ih)/2",
        str(output),
    ], check=True, capture_output=True)


def fit_without_crop(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    """Fit an image inside a fixed canvas without cutting off its subject."""
    image = image.convert("RGB")
    fitted = ImageOps.contain(image, size, method=Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", size, (8, 10, 14))
    canvas.paste(fitted, ((size[0] - fitted.width) // 2, (size[1] - fitted.height) // 2))
    return canvas


def make_contact_sheet(items: list[dict[str, Any]], output: Path) -> None:
    if not items:
        return
    rows = math.ceil(len(items) / COLS)
    sheet = Image.new("RGB", (COLS * TILE_W, rows * (TILE_H + LABEL_H)), (18, 20, 26))
    draw = ImageDraw.Draw(sheet)
    for idx, item in enumerate(items):
        x = (idx % COLS) * TILE_W
        y = (idx // COLS) * (TILE_H + LABEL_H)
        with Image.open(item["thumbnail"]) as source:
            im = fit_without_crop(source, (TILE_W, TILE_H))
        sheet.paste(im, (x, y))
        label = item["label"][:54]
        draw.text((x + 8, y + TILE_H + 10), label, fill=(245, 245, 245))
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output, quality=88)


def run_intake(project: Path, input_dir: Path, sample_count: int = 8) -> dict[str, Any]:
    project = project.resolve()
    input_dir = input_dir.resolve()
    if not input_dir.is_dir():
        raise FileNotFoundError(f"Media input folder not found: {input_dir}")
    if not 2 <= sample_count <= 24:
        raise ValueError("sample_count must be between 2 and 24")

    output_dir = project / "media_intake"
    frames_dir = output_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    supported_exts = VIDEO_EXTS | IMAGE_EXTS
    discovered = sorted(p for p in input_dir.rglob("*") if p.is_file())
    # Never re-ingest generated thumbnails/reports when the project root itself is used as input.
    files = [p for p in discovered if p.suffix.lower() in supported_exts and not p.is_relative_to(output_dir)]
    ignored_files = [
        {"file": str(p.relative_to(project)) if p.is_relative_to(project) else str(p),
         "extension": p.suffix.lower() or "(none)"}
        for p in discovered if p.suffix.lower() not in supported_exts and not p.is_relative_to(output_dir)
    ]
    records: list[dict[str, Any]] = []
    tiles: list[dict[str, Any]] = []

    for index, source in enumerate(files):
        record: dict[str, Any] = {
            "file": str(source.relative_to(project)) if source.is_relative_to(project) else str(source),
            "kind": "video" if source.suffix.lower() in VIDEO_EXTS else "image",
            "size_bytes": source.stat().st_size,
            "status": "ok",
        }
        try:
            if record["kind"] == "video":
                meta = probe_video(source)
                record.update(meta)
                times = sample_times(meta["duration_seconds"], sample_count)
                record["sample_frames"] = []
                for frame_no, timestamp in enumerate(times):
                    thumb = frames_dir / f"{index:03d}_{frame_no:02d}.jpg"
                    extract_frame(source, timestamp, thumb)
                    record["sample_frames"].append({"time_seconds": timestamp, "thumbnail": str(thumb.relative_to(project))})
                    tiles.append({"thumbnail": thumb, "label": f"{source.name} | {timestamp:.2f}s"})
            else:
                with Image.open(source) as raw:
                    im = ImageOps.exif_transpose(raw)
                    record.update({"width": im.width, "height": im.height, "format": im.format})
                    thumb = frames_dir / f"{index:03d}_image.jpg"
                    fit_without_crop(im, (320, 180)).save(thumb, quality=88)
                record["thumbnail"] = str(thumb.relative_to(project))
                tiles.append({"thumbnail": thumb, "label": source.name})
        except Exception as exc:
            record["status"] = "error"
            record["error"] = str(exc)
        records.append(record)

    sheet_path = output_dir / "contact_sheet.jpg"
    make_contact_sheet(tiles, sheet_path)
    report = {
        "version": 1,
        "input_directory": str(input_dir),
        "file_count": len(records),
        "usable_count": sum(1 for r in records if r["status"] == "ok"),
        "error_count": sum(1 for r in records if r["status"] != "ok"),
        "ignored_count": len(ignored_files),
        "ignored_files": ignored_files,
        "files": records,
        "contact_sheet": str(sheet_path.relative_to(project)) if tiles else None,
        "note": "Source files are read-only; contact sheet is for AI-assisted visual inspection.",
    }
    (output_dir / "media_inventory.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, type=Path)
    parser.add_argument("--input", default="media_inbox")
    parser.add_argument("--sample-count", type=int, default=8)
    args = parser.parse_args()
    project = args.project.resolve()
    input_dir = Path(args.input)
    if not input_dir.is_absolute():
        input_dir = project / input_dir
    report = run_intake(project, input_dir, args.sample_count)
    print(json.dumps({
        "status": "ok",
        "file_count": report["file_count"],
        "usable_count": report["usable_count"],
        "contact_sheet": report["contact_sheet"],
        "inventory": "media_intake/media_inventory.json",
    }, indent=2))


if __name__ == "__main__":
    main()
