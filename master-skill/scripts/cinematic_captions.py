#!/usr/bin/env python3
"""Pillow Cinematic Caption Engine for SparkEdge Studio (Roman Hinglish & English, 1080x1920 & 16:9).

Adapted from cinematic-skill-main/skills/cinematic-film/scripts/captions.py (MIT License).
Copyright (c) cinematic-skill contributors. Adapted for SparkEdge Studio without Skia/Playwright.

Supports:
  - Roman Hinglish and English captions via LatinFontRenderer (Noto Sans, no RAQM/Devanagari needed)
  - Four styles: highlighter, clean, paper, redbar
  - Both SparkEdge data/lines.json + data/words.json and cinematic timing.json formats
  - 1080x1920 YouTube Shorts / Reels safe-zone positioning
  - SRT export (write_srt) with strict audio-duration clamping and zero/negative cue prevention
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw

from hindi_font_renderer import DualFontRenderer

HILITE = (246, 206, 46)
CREAM = (250, 247, 240)
DARK_INK = (18, 16, 14)
REDBAR_BG = (176, 24, 20)
PAPER_BG = (240, 236, 226)

MAX_WORDS = {"highlighter": 5, "clean": 8, "paper": 7, "redbar": 4}
_LATIN_WORD_RE = re.compile(r"[^A-Za-z0-9]")
_END_PUNCT = set(",.?!;:।॥؟")


def clamp(x: float, a: float = 0.0, b: float = 1.0) -> float:
    return a if x < a else b if x > b else x


def ease_out_cubic(x: float) -> float:
    x = clamp(x)
    return 1.0 - (1.0 - x) ** 3


def ramp(t: float, t0: float, dur: float) -> float:
    return clamp((t - t0) / dur) if dur > 0 else float(t >= t0)


def _word_weight(w: str) -> float:
    letters = sum(1 for ch in w if ch.isalnum())
    if re.search(r"\d", w):
        digits = len(re.sub(r"[^0-9]", "", w))
        letters = max(letters, 6 * digits // 2 + 4)
    return float(max(1, letters))


def words_with_times_from_segment(seg: Dict[str, Any]) -> List[Tuple[str, float]]:
    """Fallback estimated word start times for a timing.json segment (Roman Hinglish / English)."""
    disp = str(seg.get("caption") or seg.get("text") or "").replace('"', "").split()
    if not disp:
        return []
    weights = [_word_weight(w) for w in disp]
    total = sum(weights) or 1.0
    acc = 0.0
    start = float(seg["start"])
    dur = max(0.05, float(seg["end"]) - start)
    out = []
    for w, wt in zip(disp, weights):
        out.append((w, start + dur * acc / total))
        acc += wt
    return out


def chunks_from_sparkedge(
    lines_data: Dict[str, Any],
    words_data: Optional[List[Dict[str, Any]]],
    style: str,
) -> List[Dict[str, Any]]:
    """Build caption chunks from SparkEdge data/lines.json + optional data/words.json."""
    mx = MAX_WORDS.get(style, 5)
    total_dur = float(lines_data.get("duration", 0.0))
    lines = lines_data.get("lines", [])
    out: List[Dict[str, Any]] = []

    for idx, line in enumerate(lines):
        if words_data:
            ws = [(w["w"], float(w["s"])) for w in words_data if w.get("line") == idx]
        else:
            ws = []
        if not ws:
            ws = words_with_times_from_segment(line)
        if not ws:
            continue

        cur: List[Tuple[str, float]] = []
        line_chunks: List[Dict[str, Any]] = []
        for i, (w, t) in enumerate(ws):
            cur.append((w, t))
            at_punct = bool(w) and (w[-1] in _END_PUNCT) and len(cur) >= max(2, mx // 2)
            if len(cur) >= mx or at_punct or i == len(ws) - 1:
                line_chunks.append({"words": cur, "t0": cur[0][1]})
                cur = []

        for a, b in zip(line_chunks, line_chunks[1:]):
            a["t1"] = max(a["t0"] + 0.05, b["t0"])
        end_t = float(line.get("end", ws[-1][1] + 0.4))
        last_t1 = min(total_dur, end_t + 0.25) if total_dur > 0 else (end_t + 0.25)
        line_chunks[-1]["t1"] = max(line_chunks[-1]["t0"] + 0.05, last_t1)
        if total_dur > 0:
            line_chunks[-1]["t1"] = min(total_dur, line_chunks[-1]["t1"])
        out.extend(line_chunks)
    return out


def chunks_from_timing_json(timing: Dict[str, Any], style: str) -> List[Dict[str, Any]]:
    """Build caption chunks from cinematic-film timing.json."""
    mx = MAX_WORDS.get(style, 5)
    total_dur = float(timing.get("total_duration", 0.0))
    out: List[Dict[str, Any]] = []
    for seg in timing.get("segments", []):
        ws = words_with_times_from_segment(seg)
        if not ws:
            continue
        cur: List[Tuple[str, float]] = []
        line_chunks: List[Dict[str, Any]] = []
        for i, (w, t) in enumerate(ws):
            cur.append((w, t))
            at_punct = bool(w) and (w[-1] in _END_PUNCT) and len(cur) >= max(2, mx // 2)
            if len(cur) >= mx or at_punct or i == len(ws) - 1:
                line_chunks.append({"words": cur, "t0": cur[0][1]})
                cur = []
        for a, b in zip(line_chunks, line_chunks[1:]):
            a["t1"] = max(a["t0"] + 0.05, b["t0"])
        last_t1 = float(seg["end"]) + 0.25
        if total_dur > 0:
            last_t1 = min(total_dur, last_t1)
        line_chunks[-1]["t1"] = max(line_chunks[-1]["t0"] + 0.05, last_t1)
        out.extend(line_chunks)
    return out


def write_srt(chunks: List[Dict[str, Any]], total_duration: float, out_path: Path) -> Path:
    if total_duration <= 0:
        raise ValueError(f"total_duration must be > 0 for SRT export, got {total_duration}")

    def fmt_ts(sec: float) -> str:
        ms = max(0, int(round(sec * 1000)))
        return f"{ms // 3600000:02d}:{(ms // 60000) % 60:02d}:{(ms // 1000) % 60:02d},{ms % 1000:03d}"

    rows: List[str] = []
    cue_idx = 1
    for c in chunks:
        t0 = max(0.0, float(c["t0"]))
        t1 = min(float(c["t1"]), float(total_duration))
        if t0 >= total_duration or t1 <= t0:
            continue
        text = " ".join(w for w, _ in c["words"]).strip()
        if not text:
            continue
        rows.extend([str(cue_idx), f"{fmt_ts(t0)} --> {fmt_ts(t1)}", text, ""])
        cue_idx += 1

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(rows), encoding="utf-8")
    return out_path


class CinematicCaptions:
    """Pillow Latin caption renderer supporting 1080x1920 portrait and 16:9 landscape."""

    def __init__(
        self,
        style: str,
        width: int,
        height: int,
        chunks: List[Dict[str, Any]],
        renderer: Optional[DualFontRenderer] = None,
    ):
        if style not in MAX_WORDS:
            raise ValueError(f"Unsupported caption style: {style}")
        self.style = style
        self.W = int(width)
        self.H = int(height)
        self.portrait = self.H > self.W
        self.k = min(self.W, self.H) / 1080.0
        self.chunks = chunks
        self.r = renderer or DualFontRenderer()
        self.y_anchor = int(self.H * (0.76 if self.portrait else 0.87))

    def active(self, t: float) -> Optional[Dict[str, Any]]:
        for c in self.chunks:
            if c["t0"] - 0.05 <= t < c["t1"]:
                return c
        return None

    def render_layer(self, t: float) -> Optional[Image.Image]:
        c = self.active(t)
        if c is None:
            return None
        img = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        getattr(self, f"_{self.style}")(img, draw, c, t)
        return img

    def _fit_rows(
        self, draw: ImageDraw.ImageDraw, words: List[Tuple[str, float]], size: int, bold: bool, max_w: float
    ) -> List[List[Tuple[str, float]]]:
        rows: List[List[Tuple[str, float]]] = []
        cur: List[Tuple[str, float]] = []
        for item in words:
            cand = cur + [item]
            txt = " ".join(w for w, _ in cand)
            w_px, _, _ = self.r.measure_text(draw, txt, size, bold=bold)
            if cur and w_px > max_w:
                rows.append(cur)
                cur = [item]
            else:
                cur = cand
        if cur:
            rows.append(cur)
        return rows

    def _highlighter(self, img: Image.Image, draw: ImageDraw.ImageDraw, c: Dict[str, Any], t: float) -> None:
        size = max(24, int(round(52 * self.k)))
        a = ramp(t, c["t0"] - 0.05, 0.12) * (1.0 - ramp(t, c["t1"] - 0.08, 0.08))
        alpha_u8 = int(255 * clamp(a))
        if alpha_u8 <= 2:
            return

        words = [(w.upper(), wt) for w, wt in c["words"]]
        max_w = self.W * 0.84
        rows = self._fit_rows(draw, words, size, bold=True, max_w=max_w)

        cur_idx = 0
        if t >= words[0][1]:
            cur_idx = max(i for i, (_, wt) in enumerate(words) if wt <= t + 0.02)

        line_h = int(round(size * 1.42))
        gap = size * 0.28
        pad_x = int(round(26 * self.k))
        pad_y = int(round(16 * self.k))

        row_widths = []
        for row in rows:
            ws = [self.r.measure_text(draw, w, size, bold=True)[0] for w, _ in row]
            rw = sum(ws) + gap * max(0, len(row) - 1)
            row_widths.append((rw, ws))

        box_w = max(rw for rw, _ in row_widths) + 2 * pad_x
        box_h = len(rows) * line_h + 2 * pad_y
        bx0 = int(round(self.W / 2 - box_w / 2))
        by0 = int(round(self.y_anchor - box_h / 2))

        draw.rounded_rectangle(
            [bx0, by0, bx0 + box_w, by0 + box_h],
            radius=int(round(12 * self.k)),
            fill=(10, 9, 8, int(175 * a)),
        )

        flat_i = 0
        for r_idx, (row, (rw, ws)) in enumerate(zip(rows, row_widths)):
            rx = self.W / 2 - rw / 2
            base_y = by0 + pad_y + r_idx * line_h + size * 0.96
            for (w, wt), wd in zip(row, ws):
                if flat_i == cur_idx:
                    u = ease_out_cubic(ramp(t, wt, 0.12))
                    pad_h = 8 * self.k
                    hx0 = int(round(rx - pad_h))
                    hx1 = int(round(rx - pad_h + (wd + 2 * pad_h) * u))
                    hy0 = int(round(base_y - size * 0.92))
                    hy1 = int(round(base_y + size * 0.28))
                    self.r.draw_text(draw, (rx, base_y), w, size, fill=(*CREAM, alpha_u8), bold=True)
                    if hx1 > hx0:
                        draw.rounded_rectangle([hx0, hy0, hx1, hy1], radius=int(round(6 * self.k)), fill=(*HILITE, int(245 * a)))
                        if u > 0.25:
                            self.r.draw_text(draw, (rx, base_y), w, size, fill=(*DARK_INK, alpha_u8), bold=True)
                else:
                    self.r.draw_text(draw, (rx + 2 * self.k, base_y + 3 * self.k), w, size, fill=(0, 0, 0, int(160 * a)), bold=True)
                    self.r.draw_text(draw, (rx, base_y), w, size, fill=(*CREAM, alpha_u8), bold=True)
                rx += wd + gap
                flat_i += 1

    def _clean(self, img: Image.Image, draw: ImageDraw.ImageDraw, c: Dict[str, Any], t: float) -> None:
        size = max(22, int(round(46 * self.k)))
        a = ramp(t, c["t0"] - 0.05, 0.14) * (1.0 - ramp(t, c["t1"] - 0.12, 0.12))
        alpha_u8 = int(255 * clamp(a))
        if alpha_u8 <= 2:
            return

        g_top = int(self.H * (0.62 if self.portrait else 0.70))
        grad = np.zeros((self.H - g_top, self.W, 4), dtype=np.uint8)
        ramp_arr = np.linspace(0, 185 * a, self.H - g_top, dtype=np.float32)[:, None]
        grad[:, :, 3] = np.clip(ramp_arr, 0, 255).astype(np.uint8)
        img.alpha_composite(Image.fromarray(grad, "RGBA"), dest=(0, g_top))

        txt = " ".join(w for w, _ in c["words"])
        lines = self.r.wrap_text(draw, txt, self.W * 0.84, size, bold=False)
        line_h = int(round(size * 1.35))
        y0 = self.y_anchor - (len(lines) - 1) * line_h / 2
        for i, ln in enumerate(lines):
            by = y0 + i * line_h
            self.r.draw_text(draw, (self.W / 2 + 2 * self.k, by + 3 * self.k), ln, size, fill=(0, 0, 0, int(210 * a)), bold=False, align="center")
            self.r.draw_text(draw, (self.W / 2, by), ln, size, fill=(252, 250, 245, alpha_u8), bold=False, align="center")

    def _paper(self, img: Image.Image, draw: ImageDraw.ImageDraw, c: Dict[str, Any], t: float) -> None:
        size = max(20, int(round(40 * self.k)))
        a = ramp(t, c["t0"] - 0.05, 0.12) * (1.0 - ramp(t, c["t1"] - 0.10, 0.10))
        alpha_u8 = int(255 * clamp(a))
        if alpha_u8 <= 2:
            return

        txt = " ".join(w for w, _ in c["words"])
        lines = self.r.wrap_text(draw, txt, self.W * 0.80, size, bold=False)
        max_lw = max(self.r.measure_text(draw, ln, size, bold=False)[0] for ln in lines)
        line_h = int(round(size * 1.35))
        box_w = int(round(max_lw + 56 * self.k))
        box_h = int(round(len(lines) * line_h + 32 * self.k))

        strip = Image.new("RGBA", (box_w + 24, box_h + 24), (0, 0, 0, 0))
        sd = ImageDraw.Draw(strip)
        rng = np.random.default_rng(int(c["t0"] * 10))
        n_pts = 20
        poly = []
        for i in range(n_pts + 1):
            poly.append((12 + box_w * i / n_pts, 12 + float(rng.uniform(-2.5, 2.5) * self.k)))
        for i in range(n_pts + 1):
            poly.append((12 + box_w * (n_pts - i) / n_pts, 12 + box_h + float(rng.uniform(-2.5, 2.5) * self.k)))
        sd.polygon(poly, fill=(*PAPER_BG, int(246 * a)))

        for i, ln in enumerate(lines):
            by = 12 + 16 * self.k + i * line_h + size * 0.88
            self.r.draw_text(sd, (12 + box_w / 2, by), ln, size, fill=(24, 22, 20, alpha_u8), bold=False, align="center")

        rot = strip.rotate(0.8, resample=Image.BICUBIC, expand=True)
        px = int(round(self.W / 2 - rot.width / 2))
        py = int(round(self.y_anchor - rot.height / 2))
        img.alpha_composite(rot, dest=(px, py))

    def _redbar(self, img: Image.Image, draw: ImageDraw.ImageDraw, c: Dict[str, Any], t: float) -> None:
        size = max(24, int(round(50 * self.k)))
        u = ease_out_cubic(ramp(t, c["t0"] - 0.05, 0.20))
        a = ramp(t, c["t0"] - 0.05, 0.08) * (1.0 - ramp(t, c["t1"] - 0.08, 0.08))
        alpha_u8 = int(255 * clamp(a))
        if alpha_u8 <= 2:
            return

        txt = " ".join(w.upper() for w, _ in c["words"])
        lines = self.r.wrap_text(draw, txt, self.W * 0.82, size, bold=True)
        max_lw = max(self.r.measure_text(draw, ln, size, bold=True)[0] for ln in lines)
        line_h = int(round(size * 1.35))
        box_w = int(round((max_lw + 48 * self.k) * u))
        box_h = int(round(len(lines) * line_h + 24 * self.k))
        x0 = int(round(self.W / 2 - (max_lw + 48 * self.k) / 2))
        y0 = int(round(self.y_anchor - box_h / 2))

        if box_w > 4:
            draw.rectangle([x0 + int(5 * self.k), y0 + int(7 * self.k), x0 + box_w + int(5 * self.k), y0 + box_h + int(7 * self.k)], fill=(0, 0, 0, int(120 * a)))
            draw.rectangle([x0, y0, x0 + box_w, y0 + box_h], fill=(*REDBAR_BG, int(245 * a)))
        if u > 0.35:
            for i, ln in enumerate(lines):
                by = y0 + 12 * self.k + i * line_h + size * 0.90
                self.r.draw_text(draw, (self.W / 2, by), ln, size, fill=(252, 249, 242, alpha_u8), bold=True, align="center")

