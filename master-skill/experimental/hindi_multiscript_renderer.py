#!/usr/bin/env python3
"""Dual-font Pillow+RAQM text renderer for Devanagari Hindi, Roman Hinglish, and Mixed captions.

Discovers system fonts at runtime via fc-match (never bundles .ttf/.otf files):
  - Devanagari runs (\u0900-\u097F, \uA8E0-\uA8FF): Noto Sans Devanagari
  - Latin / Digits / ASCII punctuation runs: Noto Sans

Uses Pillow's Layout.RAQM (HarfBuzz + FriBidi) and baseline anchoring ('ls') so
matras, half-letters, conjuncts, and mixed Hindi+English runs align cleanly without missing-glyph boxes.
"""
from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import List, Optional, Tuple

from PIL import ImageDraw, ImageFont, features


def _is_devanagari_char(ch: str) -> bool:
    cp = ord(ch)
    return (0x0900 <= cp <= 0x097F) or (0xA8E0 <= cp <= 0xA8FF) or (0x1CD0 <= cp <= 0x1CFF)


def segment_script_runs(text: str) -> List[Tuple[str, str]]:
    """Split text into [(substring, 'devanagari' | 'latin'), ...]."""
    if not text:
        return []
    runs: List[Tuple[str, str]] = []
    cur_chars: List[str] = []
    cur_script: Optional[str] = None

    for ch in text:
        if _is_devanagari_char(ch):
            script = "devanagari"
        elif ch in ("\u200c", "\u200d"):  # ZWNJ / ZWJ stay with current script
            script = cur_script or "devanagari"
        elif ch.isspace():
            script = cur_script or "latin"
        else:
            script = "latin"

        if cur_script is None:
            cur_script = script
            cur_chars.append(ch)
        elif script == cur_script:
            cur_chars.append(ch)
        else:
            runs.append(("".join(cur_chars), cur_script))
            cur_chars = [ch]
            cur_script = script

    if cur_chars and cur_script is not None:
        runs.append(("".join(cur_chars), cur_script))
    return runs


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


@dataclass(frozen=True)
class FontPair:
    devanagari_regular: str
    devanagari_bold: str
    latin_regular: str
    latin_bold: str
    raqm_available: bool

    @classmethod
    def discover(cls) -> "FontPair":
        raqm = bool(features.check_feature("raqm"))
        dev_reg = fc_match_font("Noto Sans Devanagari:style=Regular") or fc_match_font("Noto Sans Devanagari")
        dev_bold = fc_match_font("Noto Sans Devanagari:style=Bold") or dev_reg
        lat_reg = fc_match_font("Noto Sans:style=Regular") or fc_match_font("Noto Sans")
        lat_bold = fc_match_font("Noto Sans:style=Bold") or lat_reg

        if not dev_reg:
            raise RuntimeError("Noto Sans Devanagari font not found via fc-match.")
        if not lat_reg:
            lat_reg = dev_reg
            lat_bold = dev_bold or dev_reg

        return cls(
            devanagari_regular=dev_reg,
            devanagari_bold=dev_bold or dev_reg,
            latin_regular=lat_reg,
            latin_bold=lat_bold or lat_reg,
            raqm_available=raqm,
        )


class DualFontRenderer:
    def __init__(self, fonts: Optional[FontPair] = None):
        self.fonts = fonts or FontPair.discover()
        self.layout = ImageFont.Layout.RAQM if self.fonts.raqm_available else ImageFont.Layout.BASIC
        self._cache: dict[tuple[str, int, bool], ImageFont.FreeTypeFont] = {}

    def get_font(self, script: str, size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
        key = (script, int(size), bool(bold))
        if key not in self._cache:
            if script == "devanagari":
                path = self.fonts.devanagari_bold if bold else self.fonts.devanagari_regular
            else:
                path = self.fonts.latin_bold if bold else self.fonts.latin_regular
            self._cache[key] = ImageFont.truetype(path, int(size), layout_engine=self.layout)
        return self._cache[key]

    def _run_advance(self, draw: ImageDraw.ImageDraw, run: str, script: str, size: int, bold: bool) -> float:
        font = self.get_font(script, size, bold)
        kwargs = {"direction": "ltr"}
        if script == "devanagari":
            kwargs["language"] = "hi"
        return float(draw.textlength(run, font=font, **kwargs))

    def measure_text(self, draw: ImageDraw.ImageDraw, text: str, size: int, bold: bool = False) -> Tuple[float, int, int]:
        """Return (total_width, max_ascent, max_descent)."""
        runs = segment_script_runs(text)
        total_w = 0.0
        max_asc, max_desc = 0, 0
        for run, script in runs:
            font = self.get_font(script, size, bold)
            asc, desc = font.getmetrics()
            max_asc = max(max_asc, asc)
            max_desc = max(max_desc, desc)
            total_w += self._run_advance(draw, run, script, size, bold)
        if not runs:
            asc, desc = self.get_font("latin", size, bold).getmetrics()
            return 0.0, asc, desc
        return total_w, max_asc, max_desc

    def wrap_text(self, draw: ImageDraw.ImageDraw, text: str, max_width: float, size: int, bold: bool = False) -> List[str]:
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
        """Draw mixed Devanagari/Latin text with baseline alignment ('ls'). Returns total width."""
        total_w, max_asc, _ = self.measure_text(draw, text, size, bold)
        x, y = float(xy[0]), float(xy[1])
        if align == "center":
            x -= total_w / 2.0
        elif align == "right":
            x -= total_w

        base_y = y if baseline else (y + max_asc)
        cx = x
        for run, script in segment_script_runs(text):
            font = self.get_font(script, size, bold)
            kwargs = {"direction": "ltr", "anchor": "ls"}
            if script == "devanagari":
                kwargs["language"] = "hi"
            draw.text((cx, base_y), run, font=font, fill=fill, **kwargs)
            cx += self._run_advance(draw, run, script, size, bold)
        return total_w

