# SparkEdge Studio — Runtime Dependencies

This file describes the **Master Skill** runtime only. It is separate from
`source-packages/cinematic-skill/requirements.txt`, which belongs to the
preserved third-party Cinematic Film source package and includes Skia.

## Supported core runtime

- Python **3.11 or newer**.
- FFmpeg and FFprobe available on `PATH`; the supported video export path needs
  the `libx264` video encoder and `aac` audio encoder.
- Fontconfig's `fc-match` command.
- Noto Sans (Latin) and Noto Sans Devanagari font files.
- Pillow built with **RAQM** (HarfBuzz/FriBidi) for correct Devanagari shaping.

### Python packages

The tested baseline is pinned in [`requirements.txt`](requirements.txt):

| Package | Why it is required |
|---|---|
| NumPy | Audio sample processing, rendering and timing helpers |
| Pillow | Image composition, captions, thumbnails and contact sheets |
| SciPy | Audio signal generation and WAV operations |
| fontTools | Font cmap/glyph coverage verification |

Install only in an environment where package installation is approved:

```bash
python3 -m pip install -r requirements.txt
python3 -m pip check
```

The pins (NumPy 2.4.6, Pillow 13.0.0, SciPy 1.17.1 and fontTools 4.69.1)
were observed in the successful GitHub Actions run on Python 3.11. They are a
reproducible tested baseline, not a claim that the active Gemini runtime
already contains them. Do not install or upgrade packages in Gemini without
explicit approval.

### Linux system packages

The GitHub Actions Linux environment installs:

```bash
sudo apt-get install -y ffmpeg fontconfig fonts-dejavu-core fonts-noto-core
```

Package names differ on other operating systems. Check the actual environment
rather than blindly running this command outside Ubuntu.

## Required preflight

Run from the Master Skill directory (or adjust the script path):

```bash
python3 scripts/check_dependencies.py
```

The preflight checks Python version, imports and versions, Pillow RAQM, Latin
and Devanagari font discovery, a real mixed-script text draw, FFmpeg/FFprobe,
and the H.264/AAC encoders. A failed Devanagari/font/RAQM check is a release
blocker for Devanagari captions; do not silently fall back to broken glyphs.
Roman Hinglish may be used only when it is an editorially acceptable choice.

## Optional / excluded dependencies

- `render_reel.py` is a retained legacy HTML-canvas renderer. It imports
  Playwright and requires a separately installed Chromium browser. Neither
  Playwright nor Chromium is part of the supported core renderer, CI baseline,
  or default install. Do not install them unless that legacy renderer is
  explicitly selected and separately approved/tested.
- Skia is **not** required by the Master Skill. The Skia dependency in
  `source-packages/cinematic-skill/requirements.txt` belongs only to the
  preserved source package.
- Three.js/browser/GPU capture, WhisperX, ASR downloads and network media
  fetchers are not core dependencies. Do not imply they are available.
- FFmpeg is a system executable, not a pip dependency. The Master Skill does
  not download FFmpeg, fonts or browser binaries.

## CI coverage and limits

GitHub Actions installs this pinned Python manifest and the Linux system
packages, runs the dependency preflight, compiles the scripts, runs the
branding timeline tests and the regression suite. This verifies the
repository's Python 3.11 Linux baseline only. It does not prove that the
active Gemini environment has the same packages, fonts, codecs, permissions,
memory or filesystem layout. Run the preflight in the actual target runtime
before a production render.
