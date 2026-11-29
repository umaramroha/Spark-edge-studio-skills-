#!/usr/bin/env python3
"""Preflight the supported SparkEdge Studio renderer runtime."""
from __future__ import annotations

import shutil
import subprocess
import sys

from PIL import Image, ImageDraw, features
import fontTools
import numpy
import scipy

from hindi_font_renderer import DualFontRenderer


def run(command: list[str]) -> str:
    result = subprocess.run(command, check=True, capture_output=True, text=True, timeout=30)
    return result.stdout.strip()


def main() -> int:
    failures: list[str] = []
    if sys.version_info < (3, 11):
        failures.append(f"Python 3.11+ required; found {sys.version.split()[0]}")
    if not features.check_feature("raqm"):
        failures.append("Pillow RAQM is unavailable; Devanagari shaping is unsafe")

    for executable in ("ffmpeg", "ffprobe", "fc-match"):
        if not shutil.which(executable):
            failures.append(f"Required executable not found on PATH: {executable}")

    font_report: dict[str, str] = {}
    try:
        renderer = DualFontRenderer()
        font_report["latin"] = renderer.latin.fonts.latin_regular
        if not renderer.dev_regular:
            failures.append("Noto Sans Devanagari font was not found")
        else:
            font_report["devanagari"] = renderer.dev_regular
        if not renderer.raqm_available:
            failures.append("Pillow RAQM is required for Devanagari output")
        else:
            canvas = Image.new("RGBA", (900, 120), (0, 0, 0, 0))
            draw = ImageDraw.Draw(canvas)
            width = renderer.draw_text(draw, (8, 72), "SparkEdge Studio | हिंदी परीक्षण",
                                       42, fill=(255, 255, 255, 255))
            if width <= 0:
                failures.append("Hindi/Latin font smoke render returned no width")
    except Exception as exc:
        failures.append(f"Caption font/shaping smoke test failed: {exc}")

    if shutil.which("ffmpeg"):
        try:
            encoders = run(["ffmpeg", "-hide_banner", "-encoders"])
            for encoder in ("libx264", "aac"):
                if encoder not in encoders:
                    failures.append(f"FFmpeg encoder is unavailable: {encoder}")
        except Exception as exc:
            failures.append(f"FFmpeg encoder check failed: {exc}")

    print(f"Python: {sys.version.split()[0]}")
    print(f"NumPy: {numpy.__version__}")
    print(f"Pillow: {__import__('PIL').__version__}")
    print(f"SciPy: {scipy.__version__}")
    print(f"fontTools: {fontTools.__version__}")
    print(f"Pillow RAQM: {bool(features.check_feature('raqm'))}")
    for name, path in font_report.items():
        print(f"Font {name}: {path}")
    for executable in ("ffmpeg", "ffprobe", "fc-match"):
        print(f"{executable}: {shutil.which(executable) or 'MISSING'}")

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}", file=sys.stderr)
        return 1

    print("PASS: core SparkEdge runtime dependencies are available.")
    print("NOTE: render_reel.py is legacy; Playwright and Chromium are not core dependencies.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
