#!/usr/bin/env python3
"""Runtime Hindi/Devanagari shaping check for SparkEdge Studio.

Run inside the Gemini Skill workspace:
  python3 scripts/test_hindi_render.py
Optional output directory:
  python3 scripts/test_hindi_render.py --output-dir output/qa/hindi-test

This script does not bundle fonts. It discovers an installed Noto Sans font using
fc-match, renders a diagnostic PNG, and writes a JSON environment report.
A human visual check of the PNG is still required before claiming Hindi shaping
is production-ready.
"""
from __future__ import annotations
import argparse
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, features

SAMPLES = [
    "क्षेत्र",
    "दृष्टि",
    "प्रज्ञा",
    "स्वास्थ्य",
    "श्रद्धा",
    "स्त्री",
    "त्रिकोण",
    "कृपया",
    "हिन्दी में संयुक्त अक्षरों और मात्राओं की जाँच",
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', default='output/qa/hindi-render-test')
    args = parser.parse_args()
    out = Path(args.output_dir).expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)

    fc_match = shutil.which('fc-match')
    font_path = None
    fc_match_output = None
    if fc_match:
        try:
            proc = subprocess.run(
                [fc_match, '-f', '%{file}', 'Noto Sans Devanagari'],
                check=True, capture_output=True, text=True, timeout=10,
            )
            candidate = proc.stdout.strip()
            if candidate and Path(candidate).is_file():
                font_path = candidate
            fc_match_output = candidate
        except Exception as exc:
            fc_match_output = f'ERROR: {type(exc).__name__}: {exc}'

    raqm = bool(features.check_feature('raqm'))
    latin_font_path = None
    if fc_match:
        try:
            latin_proc = subprocess.run([fc_match, '-f', '%{file}', 'Noto Sans'], check=True, capture_output=True, text=True, timeout=10)
            latin_candidate = latin_proc.stdout.strip()
            if latin_candidate and Path(latin_candidate).is_file():
                latin_font_path = latin_candidate
        except Exception:
            pass

    report = {
        'test': 'SparkEdge Devanagari Pillow shaping test',
        'timestamp_utc': datetime.now(timezone.utc).isoformat(),
        'python': sys.version,
        'pillow': getattr(__import__('PIL'), '__version__', 'unknown'),
        'raqm_available': raqm,
        'font_family_requested': 'Noto Sans Devanagari',
        'fc_match_available': bool(fc_match),
        'fc_match_result': fc_match_output,
        'font_file_found': bool(font_path),
        'font_path': font_path,
        'latin_font_path': latin_font_path,
        'samples': SAMPLES,
        'rendered_png': str(out / 'hindi_render_test.png'),
        'visual_review_required': True,
        'status': 'NOT_RUN',
        'notes': [],
    }

    if not font_path:
        report['status'] = 'BLOCKED_NO_FONT'
        report['notes'].append('No usable Noto Sans font was found via fc-match.')
        (out / 'hindi_render_test_report.json').write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8'
        )
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 2

    layout = ImageFont.Layout.RAQM if raqm else ImageFont.Layout.BASIC
    try:
        latin_path = latin_font_path or font_path
        title_font = ImageFont.truetype(latin_path, 34, layout_engine=layout)
        sample_font = ImageFont.truetype(font_path, 42, layout_engine=layout)
        small_font = ImageFont.truetype(latin_path, 23, layout_engine=layout)
    except Exception as exc:
        report['status'] = 'BLOCKED_FONT_LOAD'
        report['notes'].append(f'Font load failed: {type(exc).__name__}: {exc}')
        (out / 'hindi_render_test_report.json').write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8'
        )
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 3

    width, height = 900, 1200
    image = Image.new('RGB', (width, height), '#101820')
    draw = ImageDraw.Draw(image)
    draw.text((48, 36), 'SPARKEDGE STUDIO — HINDI FONT TEST', font=title_font, fill='#FFFFFF')
    draw.text((48, 92), f'Font: {Path(font_path).name} | RAQM: {raqm}', font=small_font, fill='#8DD8F2')
    draw.line((48, 145, width - 48, 145), fill='#46515A', width=2)

    y = 178
    boxes = []
    for index, sample in enumerate(SAMPLES, start=1):
        label = f'{index:02d}.'
        draw.text((52, y + 6), label, font=small_font, fill='#FFB000')
        x = 125
        words = sample.split()
        lines, current = [], ''
        for word in words:
            candidate = (current + ' ' + word).strip()
            candidate_box = draw.textbbox((0, 0), candidate, font=sample_font, direction='ltr', language='hi')
            if current and candidate_box[2] > width - x - 42:
                lines.append(current)
                current = word
            else:
                current = candidate
        if current:
            lines.append(current)
        row_bottom = y
        line_boxes = []
        for line in lines:
            bbox = draw.textbbox((x, y), line, font=sample_font, direction='ltr', language='hi')
            draw.text((x, y), line, font=sample_font, fill='#FFFFFF', direction='ltr', language='hi')
            line_boxes.append(list(bbox))
            row_bottom = max(row_bottom, bbox[3])
            y += 52
        boxes.append({'sample': sample, 'lines': lines, 'bboxes': line_boxes,
                      'fits_canvas': all(b[2] <= width - 42 and b[3] <= height - 65 for b in line_boxes)})
        y = max(y, row_bottom + 34)
        if y > height - 65:
            break
    draw.line((48, height - 52, width - 48, height - 52), fill='#46515A', width=2)
    draw.text((48, height - 40), 'Inspect conjuncts, reph, matras, spacing and clipping.', font=small_font, fill='#FFDE00')

    png = out / 'hindi_render_test.png'
    image.save(png, optimize=True)
    report['layout_engine_used'] = 'RAQM' if raqm else 'BASIC_FALLBACK'
    report['rendered_samples'] = boxes
    report['all_rendered_samples_fit_canvas'] = all(item['fits_canvas'] for item in boxes)
    report['status'] = 'RENDERED_REQUIRES_VISUAL_REVIEW' if raqm else 'RENDERED_BUT_RAQM_MISSING'
    if not raqm:
        report['notes'].append('Pillow RAQM is unavailable; Basic layout is not approved for Hindi production.')
    report['notes'].append('A PNG being created does not prove correct shaping. Inspect the image visually before production use.')
    (out / 'hindi_render_test_report.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8'
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f'PNG: {png}')
    print(f'REPORT: {out / "hindi_render_test_report.json"}')
    return 0 if raqm and report['all_rendered_samples_fit_canvas'] else 4


if __name__ == '__main__':
    raise SystemExit(main())

