# SparkEdge Studio — Preserved Workflow Scripts

These scripts are copied from the existing user-supplied SparkEdge Studio Dropbox project. They are retained as supporting modules for the Master Skill; the rendering workflow has not been replaced. For the full project layout, execution order, commands and QA gate, see [`../PRODUCTION_WORKFLOW.md`](../PRODUCTION_WORKFLOW.md).

## Included modules

| Script | Role |
|---|---|
| `audio_cue_director.py` | Creates restrained scene-level SFX cue plans from an approved scene plan |
| `audio_engine.py` | Generates procedural SFX and mixes narration, effects and optional music |
| `audio_pauses.py` | Offline pause detection support |
| `music_bed.py` | Generates an original procedural background music bed |
| `hindi_font_renderer.py` | Latin, Devanagari Hindi and mixed-script caption rendering; Hindi requires Noto Sans Devanagari + Pillow RAQM |
| `test_hindi_render.py` | Hindi glyph-shaping diagnostic render test |
| `test_regression_suite.py` | Regression checks for the cinematic/Hindi workflow |
| `cinematic_captions.py` | Mixed Devanagari/Latin cinematic caption layout and rendering support |
| `cinematic_render.py` | Offline cinematic rendering with optional moving-video overlays via `media_clips.json` |
| `audio_pipeline.py` | Audio pipeline helper and mood fallbacks |
| `word_timing.py` | Word/phrase timing helper |
| `hindi_timing.py` | Hindi/Hinglish timing estimation helper; estimates are not verified forced alignment |
| `check_script.py` | Script validation helper |
| `render_reel.py` | Reel rendering entry/helper |
| `qa_frames.py` | Frame QA helper |

## Important operating notes

- These files were copied from the supplied Dropbox project; source copies remain separate.
- Do not assume every script is a standalone command. Follow the Master Skill and inspect each script's CLI/help and imports before running it.
- Check the current Gemini runtime and installed dependencies before selecting an engine.
- Do not install packages or download assets without user approval.
- Do not claim a test passed unless it was actually executed in the target runtime.
- The production caption renderer supports Devanagari and mixed Hindi/English through Pillow RAQM + Noto Sans Devanagari. The regression suite exercises this main path; run `python3 scripts/test_hindi_render.py` and visually inspect its diagnostic frame before production delivery.
- Keep the original narration duration intact; SFX metadata and tails are clamped to measured narration duration. Non-finite or out-of-range SFX cue values are rejected before mixing.
- `hindi_timing.py` supports optional `--cuts "2.4,5.8"` line-boundary anchors. Values must be finite, strictly increasing and inside detected speech; automatic pause anchors cannot cross a later locked cut. Word-level timings remain pause-anchored estimates, not forced alignment.


## Moving video overlays

`cinematic_render.py` accepts an optional project-local `media_clips.json`. Each clip entry uses `file`, `start`, `end`, optional `source_start` (seconds), and optional normalized `focus_x`/`focus_y` (0.0–1.0, default center). Paths are resolved relative to the project directory. Supplied clip audio is ignored; the narration remains the sole audio master. Video is cropped to the render aspect ratio around the selected focal point. See the Master Skill's User media intake section for the manifest example and limitations. This implementation is committed but still requires a short end-to-end test in the actual Gemini runtime before production sign-off.


## User media intake

Put supplied clips, animated GIFs and still images in `PROJECT/media_inbox/`, then run:

```bash
python scripts/media_intake.py --project PROJECT --input media_inbox --sample-count 8
```

This creates `media_intake/media_inventory.json`, extracted video sample frames and a labeled `media_intake/contact_sheet.jpg`. Source assets are read-only. Still-image thumbnails and contact-sheet tiles preserve the complete frame (letterboxed rather than center-cropped); EXIF orientation is applied before dimensions/capture. The inventory also reports unreadable files separately from unsupported extensions in `error_count`, `ignored_count` and `ignored_files`. Use the inventory and contact sheet for visual selection, then create `media_clips.json` for the renderer. GIF is treated as a video input and sampled using decoded frame timing. Semantic scene selection is performed by the active multimodal model after inspecting the contact sheet; the Python helper itself does not classify scenes.


## Brand asset integrity check

After copying approved Dropbox assets into the project-local branding folder, verify byte identity against the pinned manifest:

```bash
python scripts/verify_brand_assets.py --root PROJECT/branding --manifest brand_assets_manifest.example.json
```

The check does not enable assets or approve animation roles.

## Optional brand overlays

See [`../BRANDING_MODULE.md`](../BRANDING_MODULE.md) for the separate branding workflow and asset approval rules. Start from [`../brand_config.example.json`](../brand_config.example.json), which is safely disabled by default. Use `brand_config.json` to select the Dropbox-supplied watermark PNG and, only after visual inspection/approval, an animation GIF/MP4. Then run:

```bash
python scripts/brand_overlay.py --project PROJECT --input out/final.mp4 --out out/final_branded.mp4
```

Watermark fields: `file`, `height`, `opacity`, `position`, `margin`. Animation fields: `file`, `start`, `end`, `height`, `position`, and mandatory `approved: true`. Supported positions are the four corners and `center`. The module ignores animation audio, copies the base narration audio, and rejects a change in duration/resolution/audio codec. It does not append a separate duration-extending outro. Keep the preview-named logo reveal disabled unless approved.


## Brand asset availability

The branding package is maintained separately in Dropbox. The renderer expects a project-local `branding/` folder or a verified mounted path; it does not log into Dropbox or download files. If brand assets are not present in the current runtime, skip the overlay and continue with the base render. Never use the preview-named reveal GIF as a production asset without explicit approval. `brand_overlay.py` supports the legacy `animation` object and the newer `animations` array for separate intro/outro timing windows; each animation must have `approved: true`. All logo overlays are bounded to the output frame while preserving aspect ratio.


## Third-party notices

When packaging the Master Skill without the full source-package tree, include [`THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md). It reproduces the upstream MIT notice required for the adapted Cinematic Film caption code.
