#!/usr/bin/env python3
"""Offline integration tests for optional SparkEdge intro/outro assembly."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).with_name("branding_timeline.py")


def run(command: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(command, capture_output=True, text=True)


def make_video(path: Path, duration: float, *, audio: bool, size: str = "90x160") -> None:
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
           f"color=c=0x223344:s={size}:r=15:d={duration}"]
    if audio:
        cmd += ["-f", "lavfi", "-i", f"sine=frequency=880:sample_rate=48000:duration={duration}",
                "-shortest", "-map", "0:v:0", "-map", "1:a:0"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p"]
    if audio:
        cmd += ["-c:a", "aac"]
    cmd += [str(path)]
    result = run(cmd)
    if result.returncode:
        raise RuntimeError(result.stderr)


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="sparkedge-brand-timeline-test-") as tmp:
        root = Path(tmp)
        intro, main, outro = root / "intro.mp4", root / "main.mp4", root / "outro.mp4"
        output = root / "final.mp4"
        make_video(intro, 0.5, audio=True)
        make_video(main, 1.0, audio=True)
        make_video(outro, 0.5, audio=True)
        result = run([sys.executable, str(SCRIPT), "--input", str(main), "--intro", str(intro),
                      "--outro", str(outro), "--out", str(output), "--width", "90", "--height", "160", "--fps", "15"])
        if result.returncode:
            raise AssertionError(f"Valid bumper assembly failed: {result.stderr}\n{result.stdout}")
        report = json.loads(result.stdout)
        if report["status"] != "ok" or not report["main_reel_audio_preserved"]:
            raise AssertionError(f"Unexpected assembly report: {report}")
        if abs(report["duration_seconds"] - 2.0) > 0.25:
            raise AssertionError(f"Unexpected assembled duration: {report['duration_seconds']}")
        probe = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format",
                                "-of", "json", str(output)]).stdout)
        if not any(s.get("codec_type") == "audio" for s in probe["streams"]):
            raise AssertionError("Assembled output lost the main audio stream")
        if any(item["audio_used"] for item in report["segments"] if item["role"] != "main"):
            raise AssertionError("Bumper audio should be disabled by default")

        with_audio_output = root / "final_with_bumper_audio.mp4"
        with_audio = run([sys.executable, str(SCRIPT), "--input", str(main), "--intro", str(intro),
                          "--outro", str(outro), "--out", str(with_audio_output),
                          "--include-bumper-audio", "--width", "90", "--height", "160", "--fps", "15"])
        if with_audio.returncode:
            raise AssertionError(f"Explicit bumper-audio assembly failed: {with_audio.stderr}\\n{with_audio.stdout}")
        audio_report = json.loads(with_audio.stdout)
        if not all(item["audio_used"] for item in audio_report["segments"]):
            raise AssertionError("Explicit bumper-audio option did not include all available bumper audio")

        square = root / "square.mp4"
        make_video(square, 0.5, audio=False, size="160x160")
        rejected = run([sys.executable, str(SCRIPT), "--input", str(main), "--intro", str(square),
                        "--out", str(root / "bad.mp4"), "--width", "90", "--height", "160", "--fps", "15"])
        if rejected.returncode == 0:
            raise AssertionError("Square asset was incorrectly accepted as a 9:16 Shorts bumper")
    print("PASS: bumper assembly, narration retention, default-silent and opt-in bumper audio, and square-bumper rejection")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
