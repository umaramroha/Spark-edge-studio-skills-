# SparkEdge Studio Skills

This repository consolidates the user's existing SparkEdge Studio video-generation workflow.

## Source preservation

- `original/SKILL.md` is the preserved original working Skill, copied from Dropbox and verified after upload.
- The original renderer/workflow is the baseline. It must not be replaced by a new rendering architecture.
- Additional supplied Skills are to be reviewed and selectively merged for complementary capabilities only.
- Original SparkEdge logo artwork must remain unchanged.

## Required final deliverable

One consolidated Master Skill that retains the original workflow and integrates the best compatible features from the supplied Skills, plus the supplied channel branding assets (intro/start, outro, GIF/video assets, and watermark).

## Branding and output constraints

- Preserve the supplied master logo exactly; do not redesign or recolor it.
- Keep the cinematic SparkEdge palette and dark visual direction.
- Target vertical 9:16, 1080x1920, 30 FPS for Shorts/Reels.
- Support Hindi in Devanagari, Roman Hinglish, and English.

## Working rule

Inventory the supplied source packages, compare their actual instructions/scripts, then merge selectively. Keep source copies separate from the final Master Skill. Do not publish previews; deliver the final result and a concise verification report.


## Current implementation status

- Original Skill preserved unchanged at `original/SKILL.md` (14,097 characters); the consolidated Master Skill is maintained separately at `master-skill/SKILL.md`.
- The Master Skill keeps the existing SparkEdge renderer as its baseline and includes selective Faceless Shorts/Cinematic features.
- Direct-to-final workflow wording is aligned: no routine previews or approval stops when the brief is complete.
- 15 supporting Python scripts are present under `master-skill/scripts/`; script usage notes are in `master-skill/scripts/README.md`.
- Branding identity rules and six source logo/wordmark/watermark files are documented in `master-skill/ASSET_MANIFEST.md`. Dropbox metadata and exact source sizes were re-verified on 2026-11-28, but the binary assets are not yet in GitHub.
- Moving-video compositing has been added to `cinematic_render.py`: optional `media_clips.json` entries are probed, trimmed, center-cropped to 9:16 and overlaid on the existing narration-led timeline. The renderer change is committed; Gemini runtime/end-to-end verification is still pending. AI-assisted selection of useful moments is a Skill-level step; no built-in semantic video model or subject tracker is claimed.
- The latest Dropbox ↔ GitHub source-folder comparison is recorded in `source-packages/IMPORT_STATUS.md`; 68 source-package files remain unstaged (45 vendor files, 18 binary assets and 5 Cinematic Skill files).

**Not yet complete:** Gemini runtime and end-to-end verification of the new moving-clip path; built-in subject tracking/semantic scene selection (the Skill relies on available multimodal inspection); binary logo/watermark/GIF/MP4 transfer; full extraction/comparison of every supplied ZIP archive. Do not treat this repository as a finished production package yet.
