#!/usr/bin/env python3
"""Pillow caption fonts for Latin, Devanagari Hindi and mixed-script text.

LatinFontRenderer keeps a verified Noto Sans Latin path. DualFontRenderer adds
Noto Sans Devanagari + Pillow RAQM shaping for Hindi and mixed captions. Fonts
are discovered at runtime; no font binaries are bundled.
"""
from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import FrozenSet, List, Optional, Tuple

from fontTools.ttLib import TTFont
from PIL import ImageDraw, ImageFont, features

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


def _is_devanagari_char(ch: str) -> bool:
    cp = ord(ch)
    return (0x0900 <= cp <= 0x097F) or (0xA8E0 <= cp <= 0xA8FF) or (0x1CD0 <= cp <= 0x1CFF)


def _script_runs(text: str) -> List[Tuple[str, str]]:
    """Split text into Devanagari and Latin runs; keep spaces with the previous run."""
    runs: List[Tuple[str, str]] = []
    current: List[str] = []
    script: Optional[str] = None
    for ch in text:
        if _is_devanagari_char(ch):
            next_script = "devanagari"
        elif ch in ("\u200c", "\u200d"):
            next_script = script or "devanagari"
        elif ch.isspace():
            next_script = script or "latin"
        else:
            next_script = "latin"
        if script is None or next_script == script:
            current.append(ch)
            script = next_script
        else:
            runs.append(("".join(current), script))
            current = [ch]
            script = next_script
    if current and script:
        runs.append(("".join(current), script))
    return runs


class DualFontRenderer:
    """Mixed Hindi/English renderer. Devanagari uses Noto Sans Devanagari + Pillow RAQM.

    Latin-only text remains renderable on systems without a Devanagari font/RAQM.
    Devanagari text fails clearly rather than silently producing unshaped glyphs.
    """

    def __init__(self, fonts: Optional[FontPair] = None):
        self.latin = LatinFontRenderer(fonts=fonts)
        self.dev_regular = fc_match_font("Noto Sans Devanagari:style=Regular") or fc_match_font("Noto Sans Devanagari")
        self.dev_bold = fc_match_font("Noto Sans Devanagari:style=Bold") or self.dev_regular
        self.raqm_available = bool(features.check_feature("raqm"))
        self._cache: dict[tuple[str, int, bool], ImageFont.FreeTypeFont] = {}

    def _font(self, script: str, size: int, bold: bool) -> ImageFont.FreeTypeFont:
        key = (script, int(size), bool(bold))
        if key not in self._cache:
            if script == "latin":
                path = self.latin.fonts.latin_bold if bold else self.latin.fonts.latin_regular
                engine = ImageFont.Layout.BASIC
            else:
                if not self.dev_regular:
                    raise RuntimeError("Devanagari captions require Noto Sans Devanagari; install/provide the font in the active runtime.")
                if not self.raqm_available:
                    raise RuntimeError("Devanagari captions require Pillow RAQM (HarfBuzz/FriBidi); Basic layout is not safe for Hindi shaping.")
                path = self.dev_bold if bold else self.dev_regular
                engine = ImageFont.Layout.RAQM
            self._cache[key] = ImageFont.truetype(path, int(size), layout_engine=engine)
        return self._cache[key]

    def measure_text(self, draw: ImageDraw.ImageDraw, text: str, size: int, bold: bool = False) -> Tuple[float, int, int]:
        total, ascent, descent = 0.0, 0, 0
        for run, script in _script_runs(text):
            if script == "latin":
                width, asc, desc = self.latin.measure_text(draw, run, size, bold)
            else:
                font = self._font(script, size, bold)
                missing = check_font_coverage(self.dev_bold if bold else self.dev_regular, run)
                if missing:
                    raise ValueError(
                        f"Devanagari font {Path(self.dev_bold if bold else self.dev_regular).name} "
                        f"is missing glyph(s) {missing!r} for text {run!r}"
                    )
                width = float(draw.textlength(run, font=font, direction="ltr", language="hi"))
                asc, desc = font.getmetrics()
            total += width
            ascent = max(ascent, asc)
            descent = max(descent, desc)
        if not text:
            return 0.0, 0, 0
        return total, ascent, descent

    def wrap_text(self, draw: ImageDraw.ImageDraw, text: str, max_width: float, size: int, bold: bool = False) -> List[str]:
        words = text.split()
        lines: List[str] = []
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            width, _, _ = self.measure_text(draw, candidate, size, bold)
            if current and width > max_width:
                lines.append(current)
                current = word
            else:
                current = candidate
        if current:
            lines.append(current)
        return lines

    def draw_text(self, draw: ImageDraw.ImageDraw, xy: Tuple[float, float], text: str, size: int,
                  fill=(255, 255, 255, 255), bold: bool = False, align: str = "left",
                  baseline: bool = True) -> float:
        total_width, ascent, _ = self.measure_text(draw, text, size, bold)
        x, y = float(xy[0]), float(xy[1])
        if align == "center":
            x -= total_width / 2.0
        elif align == "right":
            x -= total_width
        base_y = y if baseline else y + ascent
        cursor_x = x
        for run, script in _script_runs(text):
            font = self._font(script, size, bold)
            if script == "latin":
                self.latin.draw_text(draw, (cursor_x, base_y), run, size, fill=fill, bold=bold, baseline=True)
                width, _, _ = self.latin.measure_text(draw, run, size, bold)
            else:
                width = float(draw.textlength(run, font=font, direction="ltr", language="hi"))
                draw.text((cursor_x, base_y), run, font=font, fill=fill, direction="ltr", language="hi", anchor="ls")
            cursor_x += width
        return total_width


# Keep LatinFontRenderer available for callers that explicitly require Roman-only text.


