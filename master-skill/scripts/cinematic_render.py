#!/usr/bin/env python3
"""Offline Pillow + NumPy + FFmpeg Cinematic Renderer for SparkEdge Studio.

Replaces Playwright (render_reel.py) and Skia (engine.py/burn_captions.py) in restricted sandboxes.
Default target: 1080x1920 (9:16), 30 FPS, H.264 (libx264) + AAC (192k).

Audio integrity guarantees:
  - Measures actual decoded audio samples (not just container metadata).
  - Never uses FFmpeg -t to truncate voiceover or time-stretch narration.
  - Writes to a temporary file and deletes partial output on FFmpeg/verification failure.
  - Verifies final MP4 video frame count, FPS, resolution, H.264/AAC codecs, and decoded audio samples.
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import time
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from cinematic_captions import (
    CinematicCaptions,
    chunks_from_sparkedge,
    chunks_from_timing_json,
    write_srt,
)
from hindi_font_renderer import DualFontRenderer

LOOKS: Dict[str, Dict[str, Any]] = {
    "charcoal": {"bg": (14, 16, 20), "accent": (246, 206, 46), "glow": (52, 72, 98), "ink": (246, 243, 236)},
    "night": {"bg": (8, 12, 24), "accent": (96, 185, 246), "glow": (36, 68, 128), "ink": (244, 247, 255)},
    "wall": {"bg": (20, 15, 12), "accent": (222, 176, 52), "glow": (88, 52, 34), "ink": (246, 240, 228)},
    "slate": {"bg": (12, 16, 22), "accent": (112, 178, 182), "glow": (42, 62, 78), "ink": (242, 246, 248)},
    "paper": {"bg": (232, 226, 214), "accent": (176, 24, 20), "glow": (210, 200, 182), "ink": (28, 24, 20)},
}


def probe_decoded_audio(path: Path) -> Tuple[int, int, float]:
    """Decode audio stream to PCM f32le and return (sample_rate, decoded_samples, decoded_duration_s)."""
    if not path.is_file():
        raise FileNotFoundError(f"Audio file not found: {path}")
    sr_out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=sample_rate", "-of", "csv=p=0", str(path)],
        text=True,
    ).strip()
    if not sr_out:
        raise ValueError(f"No audio stream found in {path}")
    sr = int(sr_out.splitlines()[0])
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a:0", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
        capture_output=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"Audio decode failed for {path}: {proc.stderr.decode('utf-8', 'replace')}")
    samples = len(proc.stdout) // 4
    if samples <= 0:
        raise ValueError(f"Empty narration/audio stream (0 decoded samples) in {path}")
    return sr, samples, samples / float(sr)


def probe_mp4_streams(path: Path) -> Dict[str, Any]:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        text=True,
    )
    data = json.loads(out)
    v_streams = [s for s in data.get("streams", []) if s.get("codec_type") == "video"]
    a_streams = [s for s in data.get("streams", []) if s.get("codec_type") == "audio"]
    if not v_streams or not a_streams:
        raise RuntimeError(f"Output MP4 missing video or audio stream: {path}")
    vs, aus = v_streams[0], a_streams[0]
    num, den = map(int, vs["r_frame_rate"].split("/"))
    return {
        "video_codec": vs.get("codec_name"),
        "audio_codec": aus.get("codec_name"),
        "width": int(vs.get("width", 0)),
        "height": int(vs.get("height", 0)),
        "fps": round(num / den, 3),
        "nb_frames": int(vs.get("nb_frames") or 0),
        "video_duration_s": float(vs.get("duration") or data["format"].get("duration") or 0.0),
        "container_duration_s": float(data["format"].get("duration") or 0.0),
    }


def load_video_clips(project: Path, audio_duration: float) -> List[Dict[str, Any]]:
    """Load and validate optional moving footage from project/media_clips.json."""
    manifest = project / "media_clips.json"
    if not manifest.is_file():
        return []
    data = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("media_clips.json: root must be an object")
    entries = data.get("clips", [])
    if not isinstance(entries, list):
        raise ValueError("media_clips.json: 'clips' must be a list")
    clips: List[Dict[str, Any]] = []
    for i, item in enumerate(entries):
        if not isinstance(item, dict) or not item.get("file"):
            raise ValueError(f"media_clips.json: clip {i} must contain a file")
        src = Path(str(item["file"]))
        if not src.is_absolute():
            src = project / src
        if not src.is_file():
            raise FileNotFoundError(f"Video clip not found: {src}")
        try:
            start = float(item.get("start", 0.0))
            end = float(item.get("end", 0.0))
            source_start = float(item.get("source_start", 0.0))
            focus_x = float(item.get("focus_x", 0.5))
            focus_y = float(item.get("focus_y", 0.5))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Invalid numeric field in media_clips.json clip {i}: {item}") from exc
        numeric = (start, end, source_start, focus_x, focus_y)
        if not all(math.isfinite(value) for value in numeric):
            raise ValueError(f"Non-finite numeric field in media_clips.json clip {i}: {item}")
        if start < 0 or end <= start or end > audio_duration + 0.001 or source_start < 0:
            raise ValueError(f"Invalid timeline/source range for clip {i}: {item}")
        if not (0.0 <= focus_x <= 1.0 and 0.0 <= focus_y <= 1.0):
            raise ValueError(f"Clip {i} focus_x/focus_y must be between 0 and 1")
        meta = json.loads(subprocess.check_output([
            "ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,duration,width,height",
            "-of", "json", str(src)
        ], text=True))
        video_streams = [x for x in meta.get("streams", []) if x.get("codec_type") == "video"]
        if not video_streams:
            raise ValueError(f"No video stream in clip: {src}")
        source_duration = float(video_streams[0].get("duration") or meta.get("format", {}).get("duration") or 0)
        if not math.isfinite(source_duration) or source_duration <= 0:
            raise ValueError(f"Could not determine a valid source duration for clip: {src}")
        wanted = end - start
        if source_start + wanted > source_duration + 0.02:
            raise ValueError(
                f"Selected source range exceeds clip duration for {src}: "
                f"requested {source_start:.3f}s + {wanted:.3f}s, source is {source_duration:.3f}s"
            )
        clips.append({"path": src, "start": start, "end": end, "source_start": source_start,
                      "focus_x": focus_x, "focus_y": focus_y, "duration": wanted})
    return clips

def build_clip_filter(clips: List[Dict[str, Any]], width: int, height: int, fps: int) -> str:
    """Build a safe FFmpeg overlay graph; supplied clip audio is deliberately ignored."""
    graph = ["[0:v]format=rgba[base0]"]
    previous = "base0"
    for i, clip in enumerate(clips):
        input_index = i + 3  # input 0 is generated frames; 1 narration; 2 caption overlay
        start = clip["start"]
        duration = clip["duration"]
        if duration <= 0:
            continue
        end = start + duration
        graph.append(
            f"[{input_index}:v:0]trim=start={clip['source_start']:.6f}:duration={duration:.6f},"
            f"setpts=PTS-STARTPTS,fps={fps},"
            f"scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height}:x='(iw-ow)*{clip['focus_x']:.4f}':y='(ih-oh)*{clip['focus_y']:.4f}',setsar=1,format=rgba[clip{i}]"
        )
        out = f"vout{i}"
        graph.append(f"[{previous}][clip{i}]overlay=0:0:eof_action=pass:shortest=0:enable='between(t,{start:.6f},{end:.6f})'[{out}]")
        previous = out
    graph.append(f"[{previous}]format=yuv420p[vout]")
    return ";".join(graph)

def make_vignette_backdrop(w: int, h: int, look_cfg: Dict[str, Any]) -> np.ndarray:
    """Create a static RGBA cinematic backdrop with radial glow + vignette + subtle grain."""
    bg = np.array(look_cfg["bg"], dtype=np.float32)
    glow = np.array(look_cfg["glow"], dtype=np.float32)

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx / w - 0.5) * 2.0
    ny = (yy / h - 0.38) * 2.0
    r2 = nx * nx + ny * ny

    glow_w = np.exp(-r2 * 1.45)[..., None]
    vig = np.clip(1.0 - 0.28 * r2, 0.52, 1.0)[..., None]

    rng = np.random.default_rng(42)
    grain = rng.normal(0.0, 3.2, size=(h, w, 1)).astype(np.float32)

    rgb = (bg[None, None, :] * (1.0 - glow_w * 0.65) + glow[None, None, :] * (glow_w * 0.65)) * vig + grain
    rgb_u8 = np.clip(rgb, 0, 255).astype(np.uint8)
    rgba = np.empty((h, w, 4), dtype=np.uint8)
    rgba[..., :3] = rgb_u8
    rgba[..., 3] = 255
    return rgba


def load_scene_image(path: Path, w: int, h: int) -> Optional[Image.Image]:
    if not path.is_file():
        return None
    im = Image.open(path).convert("RGB")
    target_w, target_h = int(w * 1.15), int(h * 1.15)
    scale = max(target_w / im.width, target_h / im.height)
    return im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)


def ken_burns_crop(im: Image.Image, w: int, h: int, progress: float, zoom_in: bool = True) -> Image.Image:
    p = max(0.0, min(1.0, progress))
    z = 1.0 + (0.08 * p if zoom_in else 0.08 * (1.0 - p))
    cw = min(im.width, max(w, int(im.width / z)))
    ch = min(im.height, max(h, int(im.height / z)))
    if cw / ch > w / h:
        cw = int(ch * w / h)
    else:
        ch = int(cw * h / w)
    x0 = max(0, (im.width - cw) // 2)
    y0 = max(0, (im.height - ch) // 2)
    return im.crop((x0, y0, x0 + cw, y0 + ch)).resize((w, h), Image.BILINEAR)


def load_project_inputs(project: Path, style: str, audio_dur: float) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], float]:
    """Load scenes + caption chunks from SparkEdge (data/lines.json) or cinematic (audio/timing.json)."""
    lines_p = project / "data/lines.json"
    words_p = project / "data/words.json"
    timing_p = project / "audio/timing.json"
    plan_p = project / "scene_plan.json"

    scenes: List[Dict[str, Any]] = []
    chunks: List[Dict[str, Any]] = []
    declared_dur = 0.0

    if lines_p.is_file():
        ldata = json.loads(lines_p.read_text(encoding="utf-8"))
        wdata = json.loads(words_p.read_text(encoding="utf-8")) if words_p.is_file() else None
        chunks = chunks_from_sparkedge(ldata, wdata, style)
        declared_dur = float(ldata.get("duration", 0.0))
        for ln in ldata.get("lines", []):
            scenes.append({"start": float(ln["start"]), "end": float(ln["end"]), "title": ln.get("title", ""), "text": ln.get("text", "")})
    elif timing_p.is_file():
        tdata = json.loads(timing_p.read_text(encoding="utf-8"))
        chunks = chunks_from_timing_json(tdata, style)
        declared_dur = float(tdata.get("total_duration", 0.0))
        for seg in tdata.get("segments", []):
            scenes.append({"start": float(seg["start"]), "end": float(seg["end"]), "title": seg.get("title", ""), "text": seg.get("caption", "")})
    else:
        raise FileNotFoundError(f"Neither {lines_p} nor {timing_p} found in {project}")

    if declared_dur > 0 and abs(declared_dur - audio_dur) > 0.35:
        raise ValueError(
            f"Audio duration mismatch: timing metadata declares {declared_dur:.3f}s, decoded audio is {audio_dur:.3f}s"
        )

    if plan_p.is_file():
        pdata = json.loads(plan_p.read_text(encoding="utf-8"))
        plan_scenes = pdata.get("scenes", [])
        if plan_scenes:
            max_end = max(float(s.get("end", 0.0)) for s in plan_scenes)
            if max_end > audio_dur + 0.25:
                raise ValueError(
                    f"Scene plan end ({max_end:.3f}s) exceeds decoded narration duration ({audio_dur:.3f}s)"
                )
            scenes = plan_scenes

    return scenes, chunks, declared_dur


def render_project(
    project: Path,
    audio_path: Path,
    out_path: Path,
    style: str = "highlighter",
    look: str = "charcoal",
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
    crf: int = 18,
    srt_out: Optional[Path] = None,
    ffmpeg_bin: str = "ffmpeg",
) -> Dict[str, Any]:
    src_sr, src_samples, audio_dur = probe_decoded_audio(audio_path)
    scenes, chunks, _ = load_project_inputs(project, style, audio_dur)
    video_clips = load_video_clips(project, audio_dur)

    if srt_out:
        write_srt(chunks, audio_dur, srt_out)

    renderer = DualFontRenderer()
    captions = CinematicCaptions(style, width, height, chunks, renderer=renderer)
    look_cfg = LOOKS.get(look, LOOKS["charcoal"])
    backdrop_rgba = make_vignette_backdrop(width, height, look_cfg)

    scene_imgs: Dict[int, Optional[Image.Image]] = {}
    for i, sc in enumerate(scenes):
        img_rel = sc.get("image")
        if img_rel:
            p = Path(img_rel)
            if not p.is_absolute():
                p = project / p
            scene_imgs[i] = load_scene_image(p, width, height)

    n_frames = max(1, int(math.ceil(audio_dur * fps)))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_out = out_path.with_name(f".tmp_{out_path.name}")
    if tmp_out.exists():
        tmp_out.unlink()

    # Do NOT pass -t to ffmpeg: video has ceil(audio_dur * fps) frames so full audio is preserved.
    caption_temp = tempfile.TemporaryDirectory(prefix="sparkedge_caption_layers_") if video_clips else None
    caption_dir = Path(caption_temp.name) if caption_temp else None
    if caption_dir is not None:
        # Materialize the complete transparent caption sequence before FFmpeg opens it.
        for cap_idx in range(n_frames):
            layer = captions.render_layer(cap_idx / fps)
            if layer is None:
                layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            elif layer.size != (width, height):
                raise RuntimeError(f"Caption layer size mismatch: {layer.size}")
            layer.save(caption_dir / f"cap_{cap_idx:06d}.png")
    cmd = [
        ffmpeg_bin, "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}", "-r", str(fps), "-i", "-",
        "-i", str(audio_path),
    ]
    if caption_dir is not None:
        cmd.extend(["-framerate", str(fps), "-i", str(caption_dir / "cap_%06d.png")])
    for clip in video_clips:
        cmd.extend(["-i", str(clip["path"])])
    if video_clips:
        graph = build_clip_filter(video_clips, width, height, fps)
        graph = graph.replace("[vout]", "[clipsout]")
        graph += ";[2:v]format=rgba[captions];[clipsout][captions]overlay=0:0:eof_action=pass:shortest=1,format=yuv420p[vout]"
        cmd.extend(["-filter_complex", graph, "-map", "[vout]", "-map", "1:a"])
    else:
        cmd.extend(["-map", "0:v", "-map", "1:a"])
    cmd.extend([
        "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-threads", "2", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart",
        str(tmp_out),
    ])

    t_start = time.time()
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert ff.stdin is not None

    k = min(width, height) / 1080.0
    bar_h = max(4, int(round(6 * k)))
    accent = look_cfg["accent"]
    ink = look_cfg["ink"]

    try:
        for f_idx in range(n_frames):
            t = f_idx / fps
            active_i = 0
            for idx, sc in enumerate(scenes):
                if float(sc.get("start", 0.0)) <= t:
                    active_i = idx

            sc = scenes[active_i] if scenes else {"start": 0.0, "end": audio_dur, "title": "", "text": ""}
            s0 = float(sc.get("start", 0.0))
            s1 = max(s0 + 0.1, float(sc.get("end", audio_dur)))
            prog = (t - s0) / (s1 - s0)

            if active_i in scene_imgs and scene_imgs[active_i] is not None:
                base = ken_burns_crop(scene_imgs[active_i], width, height, prog, zoom_in=(active_i % 2 == 0)).convert("RGBA")
            else:
                base = Image.fromarray(backdrop_rgba, "RGBA")
                draw = ImageDraw.Draw(base)
                pw = int(round(width * min(1.0, t / max(0.01, audio_dur))))
                draw.rectangle([0, 0, pw, bar_h], fill=(*accent, 220))

                title = str(sc.get("title") or "").strip()
                if title:
                    tsize = max(28, int(round(54 * k)))
                    lines = renderer.wrap_text(draw, title, width * 0.80, tsize, bold=True)
                    y_mid = int(height * 0.34)
                    for li, ln in enumerate(lines):
                        renderer.draw_text(draw, (width / 2, y_mid + li * int(tsize * 1.35)), ln, tsize, fill=(*ink, 240), bold=True, align="center")

            if not video_clips:
                cap_layer = captions.render_layer(t)
                if cap_layer is not None:
                    base.alpha_composite(cap_layer)

            try:
                ff.stdin.write(base.convert("RGB").tobytes())
            except BrokenPipeError:
                break

        try:
            ff.stdin.close()
        except BrokenPipeError:
            pass
        rc = ff.wait()
        stderr_txt = ff.stderr.read().decode("utf-8", "replace") if ff.stderr else ""
        if rc != 0:
            raise RuntimeError(f"FFmpeg failed with exit code {rc}: {stderr_txt}")

        # Verify output MP4 streams & decoded audio samples before promoting tmp_out
        mp4_info = probe_mp4_streams(tmp_out)
        out_sr, out_samples, out_audio_dur = probe_decoded_audio(tmp_out)

        if mp4_info["video_codec"] != "h264" or mp4_info["audio_codec"] != "aac":
            raise RuntimeError(f"Unexpected codecs in output: {mp4_info}")
        if mp4_info["width"] != width or mp4_info["height"] != height:
            raise RuntimeError(f"Resolution mismatch: expected {width}x{height}, got {mp4_info['width']}x{mp4_info['height']}")
        if mp4_info["nb_frames"] != n_frames:
            raise RuntimeError(f"Frame count mismatch: expected {n_frames}, got {mp4_info['nb_frames']}")
        # AAC priming/padding can add <=2048 samples, but must never truncate source samples
        if out_samples + 2048 < src_samples:
            raise RuntimeError(f"Decoded audio samples truncated: source={src_samples}, output={out_samples}")
        if abs(mp4_info["video_duration_s"] - out_audio_dur) > 0.10:
            raise RuntimeError(f"A/V duration mismatch: video={mp4_info['video_duration_s']:.3f}s, audio={out_audio_dur:.3f}s")

        tmp_out.replace(out_path)
    except Exception:
        if tmp_out.exists():
            tmp_out.unlink()
        raise

    return {
        "status": "ok",
        "output": str(out_path),
        "width": mp4_info["width"],
        "height": mp4_info["height"],
        "fps": mp4_info["fps"],
        "video_codec": mp4_info["video_codec"],
        "audio_codec": mp4_info["audio_codec"],
        "frames_rendered": mp4_info["nb_frames"],
        "source_sample_rate": src_sr,
        "source_decoded_samples": src_samples,
        "source_audio_duration_s": round(audio_dur, 4),
        "output_sample_rate": out_sr,
        "output_decoded_samples": out_samples,
        "output_decoded_audio_duration_s": round(out_audio_dur, 4),
        "video_duration_s": round(mp4_info["video_duration_s"], 4),
        "duration_diff_s": round(abs(mp4_info["video_duration_s"] - out_audio_dur), 4),
        "elapsed_s": round(time.time() - t_start, 2),
    }


def select_audio_input(project: Path, requested: str = "") -> Path:
    """Resolve an explicit audio path or safely prefer source narration over stale mixes."""
    if requested:
        candidate = Path(requested)
        if not candidate.is_absolute():
            candidate = project / candidate
        if not candidate.is_file():
            raise FileNotFoundError(f"Requested audio file not found: {candidate}")
        return candidate
    for candidate in (project / "audio/narration.wav", project / "data/narration.wav", project / "audio/mix.wav"):
        if candidate.is_file():
            return candidate
    raise FileNotFoundError("No audio file found; pass --audio")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--project", required=True)
    ap.add_argument("--audio", default="")
    ap.add_argument("--out", default="out/final.mp4")
    ap.add_argument("--srt", default="out/captions.srt")
    ap.add_argument("--style", default="highlighter", choices=["highlighter", "clean", "paper", "redbar"])
    ap.add_argument("--look", default="charcoal", choices=list(LOOKS.keys()))
    ap.add_argument("--size", default="1080x1920")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--ffmpeg-bin", default="ffmpeg")
    a = ap.parse_args()

    proj = Path(a.project).resolve()
    w, h = map(int, a.size.lower().split("x"))

    audio = select_audio_input(proj, a.audio)

    out = Path(a.out) if Path(a.out).is_absolute() else (proj / a.out)
    srt = Path(a.srt) if Path(a.srt).is_absolute() else (proj / a.srt)

    res = render_project(
        proj, audio, out, style=a.style, look=a.look, width=w, height=h, fps=a.fps, crf=a.crf, srt_out=srt, ffmpeg_bin=a.ffmpeg_bin
    )
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()

