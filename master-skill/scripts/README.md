# SparkEdge Studio — Supporting Workflow Scripts

This directory contains the retained and added helper modules for the Master Skill. The original SparkEdge rendering workflow remains the foundation; it has not been replaced. For the full project layout, execution order, commands and QA gate, see [`../PRODUCTION_WORKFLOW.md`](../PRODUCTION_WORKFLOW.md). The supported runtime dependency contract is in [`../DEPENDENCIES.md`](../DEPENDENCIES.md), with pinned Python packages in [`../requirements.txt`](../requirements.txt).

## Included modules

| Script | Role |
|---|---|
| `audio_cue_director.py` | Creates restrained scene-level SFX cue plans from an approved scene plan |
| `audio_engine.py` | Generates procedural SFX and mixes narration, effects and optional music |
| `audio_pauses.py` | Offline pause detection support |
| `music_bed.py` | Generates an original procedural background music bed |
| `hindi_font_renderer.py` | Latin, Devanagari Hindi and mixed-script caption rendering; Hindi requires Noto Sans Devanagari + Pillow RAQM |
| `cinematic_captions.py` | Mixed Devanagari/Latin cinematic caption layout and rendering support |
| `cinematic_render.py` | Offline cinematic rendering with optional moving-video overlays via `media_clips.json` |
| `audio_pipeline.py` | Audio pipeline helper and mood fallbacks |
| `word_timing.py` | Word/phrase timing helper |
| `hindi_timing.py` | Hindi/Hinglish timing estimation helper; estimates are not verified forced alignment |
| `check_script.py` | Script validation helper |
| `check_dependencies.py` | Preflight for Python packages, Pillow RAQM, fonts, FFmpeg/FFprobe and export encoders |
| `render_reel.py` | Retained legacy HTML-canvas renderer; requires optional Playwright + Chromium and is not part of the core supported renderer |
| `media_intake.py` | Inventories supplied video/GIF/still media, extracts sample frames and creates a contact sheet |
| `brand_overlay.py` | Adds optional PNG watermark and approved timed GIF/MP4 visual overlays |
| `branding_timeline.py` | Assembles explicitly selected 9:16 intro/outro MP4s as separate timeline segments |
| `qa_frames.py` | Extracts representative frames for internal QA |
| `verify_brand_assets.py` | Checks the six static PNG files against the pinned Dropbox content-hash manifest |
| `verify_brand_media.py` | Probes repository branding media properties; does not perform visual approval |
| `test_hindi_render.py` | Hindi glyph-shaping diagnostic render test |
| `test_branding_timeline.py` | Synthetic tests for intro/main/outro assembly and audio retention |
| `test_regression_suite.py` | Regression checks for the cinematic/Hindi/audio/media workflow |

There are 22 Python files in this directory, including production helpers, verification utilities and tests.

## Important operating notes

- These files include preserved source helpers and later project additions. Source copies remain separate where applicable.
- Do not assume every script is a standalone command. Follow the Master Skill and inspect each script's CLI/help and imports before running it.
- Check the current Gemini runtime and installed dependencies before selecting an engine; run `python3 scripts/check_dependencies.py` before production rendering.
- `render_reel.py` is a legacy browser renderer, not the supported default. It requires Playwright plus Chromium; those are deliberately excluded from the core requirements and CI.
- Do not install packages or download assets without user approval.
- Do not claim a test passed unless it was actually executed in the target runtime.
- The production caption renderer supports Devanagari and mixed Hindi/English through Pillow RAQM + Noto Sans Devanagari. The regression suite exercises this main path; run `python3 scripts/test_hindi_render.py` and visually inspect its diagnostic frame before production delivery.
- Keep the original narration duration intact; SFX metadata and tails are clamped to measured narration duration. Non-finite or out-of-range SFX cue values are rejected before mixing.
- `hindi_timing.py` supports optional `--cuts "2.4,5.8"` line-boundary anchors. Values must be finite, strictly increasing and inside detected speech; automatic pause anchors cannot cross a later locked cut. Word-level timings remain pause-anchored estimates, not forced alignment.

## Moving video intake and overlays

Put supplied clips, animated GIFs and still images in `PROJECT/media_inbox/`, then run:

```bash
python scripts/media_intake.py --project PROJECT --input media_inbox --sample-count 8
```

This creates `media_intake/media_inventory.json`, extracted video sample frames and a labeled `media_intake/contact_sheet.jpg`. Source assets are read-only. Still-image thumbnails and contact-sheet tiles preserve the complete frame (letterboxed rather than center-cropped); EXIF orientation is applied before dimensions/capture. The inventory also reports unreadable files separately from unsupported extensions in `error_count`, `ignored_count` and `ignored_files`. Use the inventory and contact sheet for visual selection, then create `media_clips.json` for the renderer. GIF is treated as a video input and sampled using decoded frame timing. Semantic scene selection is performed by the active multimodal model after inspecting the contact sheet; the Python helper itself does not classify scenes.

`cinematic_render.py` accepts an optional project-local `media_clips.json`. Each clip entry uses `file`, `start`, `end`, optional `source_start` (seconds), and optional normalized `focus_x`/`focus_y` (0.0–1.0, default center). Paths are resolved relative to the project directory. Supplied clip audio is ignored; narration remains the sole audio master. The renderer supports static per-segment focal coordinates, not continuous subject tracking. Moving-video compositing has synthetic regression coverage but still requires a short end-to-end test in the actual Gemini runtime.

## Brand asset integrity and availability

The six static PNGs and four approved motion assets are committed in the repository under `assets/logo/`, `assets/watermark/` and `assets/branding/`. Copy only the assets required for a project into `PROJECT/branding/`. The active Gemini runtime is not guaranteed to have this repository mounted or to have a live Dropbox connection.

Verify the six copied static PNGs against the pinned manifest:

```bash
python scripts/verify_brand_assets.py --root PROJECT/branding --manifest brand_assets_manifest.example.json
```

This integrity check covers the six static PNG originals only. It does not verify or approve the four motion assets. Use `verify_brand_media.py` for repository-level media metadata checks; visual/sound approval remains a final-render task.

If the required files are not available in the active runtime, skip the branding pass and continue with the base render. Never redraw or substitute the logo. Never use `SPARKEDGE_ELECTRIC_LOGO_REVEAL_PREVIEW-1.gif`; it was explicitly rejected. The earlier `Gemini_Generated_Gif_npeunnpeunnpeunn.gif` and `video_20261128_000538.mp4` are superseded.

## Optional brand overlays

Start from [`../brand_config.example.json`](../brand_config.example.json), which is safely disabled by default. Use `brand_config.json` to select the optional watermark and, only when explicitly selected, a square logo GIF/MP4 overlay. Every animation overlay entry must include `approved: true`.

```bash
python scripts/brand_overlay.py --project PROJECT --input out/final.mp4 --out out/final_video.mp4
```

The overlay pass preserves the base narration audio and output duration. It does not append a separate intro/outro segment. It supports the legacy `animation` object and the newer `animations` array for separate timed overlay windows. Keep square assets square; do not use them as 9:16 bumpers.

## Optional 9:16 intro/outro bumpers

The dedicated approved Shorts intro and outro are timeline segments, not overlays. Use only the bumper(s) selected for the project:

```bash
python scripts/branding_timeline.py \
  --input out/final.mp4 \
  --intro "assets/branding/intro for shorts.mp4" \
  --outro "assets/branding/outro for Shorts.mp4" \
  --out out/final_branded.mp4
```

Omit either bumper option when it is not selected. The assembler retains the full main audio and keeps bumper audio silent by default; `--include-bumper-audio` is an explicit opt-in. Selected bumpers extend the output duration, so check the final target length and pacing. Synthetic tests verify assembly order, main-audio retention and rejection of square assets as vertical bumpers.

## Third-party notices

When packaging the Master Skill without the full source-package tree, include [`../THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md). It reproduces the upstream MIT notice required for the adapted Cinematic Film caption code.
