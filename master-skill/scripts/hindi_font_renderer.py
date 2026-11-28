#!/usr/bin/env python3
"""Latin-only Pillow text renderer for Roman Hinglish and English captions.

Discovers system Latin fonts at runtime via fc-match (never bundles .ttf/.otf files):
  - Regular & Bold: Noto Sans

No Devanagari font or Pillow RAQM dependency is required.
Verifies actual Unicode cmap glyph coverage via fontTools before rendering.
"""
from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import FrozenSet, List, Optional, Tuple

from fontTools.ttLib import TTFont
from PIL import ImageDraw, ImageFont

REQUIRED_LATIN_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,?!;:'\"-%()"


@lru_cache(maxsize=8)
def fc_match_font(pattern: str) -> Optional[str]:
    fc = shutil.which("fc-match")
    if not fc:
        return None
    try:
        proc = subprocess.run([fc, "-f", "%{file}", pattern], capture_output=True, text=True, check=True, timeout=10)
        cand = proc.stdout.strip()
        if cand and Path(cand).is_file():
            return cand
    except Exception:
        pass
    return None


@lru_cache(maxsize=16)
def load_font_cmap(font_path: str) -> FrozenSet[int]:
    with TTFont(font_path, lazy=True) as tt:
        cmap = tt.getBestCmap() or {}
        return frozenset(cmap.keys())


def check_font_coverage(font_path: str, required_chars: str) -> List[str]:
    cmap = load_font_cmap(font_path)
    return [ch for ch in required_chars if not ch.isspace() and ord(ch) not in cmap]


@dataclass(frozen=True)
class FontPair:
    latin_regular: str
    latin_bold: str

    @classmethod
    def discover(cls) -> "FontPair":
        lat_reg = fc_match_font("Noto Sans:style=Regular") or fc_match_font("Noto Sans")
        lat_bold = fc_match_font("Noto Sans:style=Bold") or lat_reg

        if not lat_reg:
            raise RuntimeError("Noto Sans Latin font not found via fc-match.")

        missing_lat = check_font_coverage(lat_reg, REQUIRED_LATIN_CHARS)
        if missing_lat:
            raise RuntimeError(
                f"Latin font {lat_reg} is missing required glyphs: {''.join(missing_lat[:12])}"
            )

        return cls(
            latin_regular=lat_reg,
            latin_bold=lat_bold or lat_reg,
        )


class LatinFontRenderer:
    def __init__(self, fonts: Optional[FontPair] = None):
        self.fonts = fonts or FontPair.discover()
        self._cache: dict[tuple[int, bool], ImageFont.FreeTypeFont] = {}

    def verify_text_coverage(self, text: str) -> None:
        missing = check_font_coverage(self.fonts.latin_regular, text)
        if missing:
            raise ValueError(
                f"Missing Latin glyph(s) {missing!r} in font {Path(self.fonts.latin_regular).name} for text {text!r}"
            )

    def get_font(self, size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
        key = (int(size), bool(bold))
        if key not in self._cache:
            path = self.fonts.latin_bold if bold else self.fonts.latin_regular
            self._cache[key] = ImageFont.truetype(path, int(size), layout_engine=ImageFont.Layout.BASIC)
        return self._cache[key]

    def measure_text(self, draw: ImageDraw.ImageDraw, text: str, size: int, bold: bool = False) -> Tuple[float, int, int]:
        self.verify_text_coverage(text)
        font = self.get_font(size, bold)
        asc, desc = font.getmetrics()
        w = float(draw.textlength(text, font=font)) if text else 0.0
        return w, asc, desc

    def wrap_text(self, draw: ImageDraw.ImageDraw, text: str, max_width: float, size: int, bold: bool = False) -> List[str]:
        self.verify_text_coverage(text)
        words = text.split()
        lines: List[str] = []
        cur = ""
        for w in words:
            cand = f"{cur} {w}".strip()
            cw, _, _ = self.measure_text(draw, cand, size, bold)
            if cur and cw > max_width:
                lines.append(cur)
                cur = w
            else:
                cur = cand
        if cur:
            lines.append(cur)
        return lines

    def draw_text(
        self,
        draw: ImageDraw.ImageDraw,
        xy: Tuple[float, float],
        text: str,
        size: int,
        fill=(255, 255, 255, 255),
        bold: bool = False,
        align: str = "left",
        baseline: bool = True,
    ) -> float:
        total_w, asc, _ = self.measure_text(draw, text, size, bold)
        x, y = float(xy[0]), float(xy[1])
        if align == "center":
            x -= total_w / 2.0
        elif align == "right":
            x -= total_w
        base_y = y if baseline else (y + asc)
        font = self.get_font(size, bold)
        draw.text((x, base_y), text, font=font, fill=fill, anchor="ls")
        return total_w


# Backward-compatible alias for existing imports
DualFontRenderer = LatinFontRenderer

