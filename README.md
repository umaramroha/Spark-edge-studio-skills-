# SparkEdge Studio Skills

This repository consolidates the user's existing SparkEdge Studio video-generation workflow.

## Source preservation

- `original/SKILL.md` is the preserved original working Skill, copied from Dropbox and verified after upload.
- The original renderer/workflow is the baseline. It must not be replaced by a new rendering architecture.
- Additional supplied Skills are to be reviewed and selectively merged for complementary capabilities only.
- The original working Skill did not contain this logo. The separate SparkEdge branding package was created later and is an optional brand layer; preserve its approved master artwork unchanged.

## Required final deliverable

One consolidated Master Skill that retains the original workflow and integrates the best compatible features from the supplied Skills, plus the separately created Dropbox channel branding assets (logo variants, intro/start, outro, GIF/video assets, and watermark).

## Branding and output constraints

- Preserve the later-created Dropbox brand master exactly; it is not part of the original Skill and must not be redesigned or recolored.
- Keep the cinematic SparkEdge palette and dark visual direction.
- Target vertical 9:16, 1080x1920, 30 FPS for Shorts/Reels.
- Support Hindi in Devanagari, Roman Hinglish, and English.

## Working rule

Inventory the supplied source packages, compare their actual instructions/scripts, then merge selectively. Keep source copies separate from the final Master Skill. Do not publish previews; deliver the final result and a concise verification report.


## Current implementation status

- Original Skill preserved unchanged at `original/SKILL.md` (14,097 characters); the consolidated Master Skill is maintained separately at `master-skill/SKILL.md`.
- The Master Skill keeps the existing SparkEdge renderer as its baseline and includes selective Faceless Shorts/Cinematic features.
- Direct-to-final workflow wording is aligned: no routine previews or approval stops when the brief is complete.
- 22 Python files are present under `master-skill/scripts/`, including production helpers, verification tools, the dependency preflight and regression tests. Key modules include `media_intake.py`, `brand_overlay.py`, `branding_timeline.py` and `check_dependencies.py`; the complete inventory and usage notes are in `master-skill/scripts/README.md`.
- The Master Skill runtime has its own pinned Python manifest and system-dependency contract in `master-skill/requirements.txt` and `master-skill/DEPENDENCIES.md`. This is separate from the source Cinematic Film package requirements.
- The later-created branding package is separate from the original Skill. All six static PNG assets and all four currently approved motion assets are committed under `master-skill/assets/`; their roles and repository paths are documented in `master-skill/ASSET_MANIFEST.md` and `master-skill/assets/README.md`. The static PNGs have source-integrity checks; motion assets have repository-level media metadata probes.
- User media intake now includes `media_intake.py`: it probes video/GIF metadata, extracts sample frames, and builds a labeled contact sheet for multimodal scene selection. `cinematic_render.py` composites selected clips from `media_clips.json`, reframes them to 9:16 using optional per-segment focal coordinates (center by default), and keeps captions above moving footage. GitHub Actions regression tests exercise media inventory, sample-frame extraction, focal-point crop, moving-video compositing, caption layering and branding overlays; synthetic test coverage is passing, including separate approved intro/outro overlay windows. Actual Gemini runtime verification remains pending. No built-in subject tracker is claimed.
- The latest Dropbox ↔ GitHub source-folder comparison is recorded in `source-packages/IMPORT_STATUS.md`; 68 source-package files remain unstaged (45 vendor files, 18 binary assets and 5 Cinematic Skill files).

**Not yet complete:** Gemini runtime and end-to-end verification of the moving-clip and branding paths; built-in continuous subject tracking (not implemented; scene selection relies on multimodal inspection); copying the committed branding assets into the active Gemini project workspace through a verified path; full extraction/comparison of every supplied ZIP archive. Do not treat repository CI or media metadata probes as proof of a successful Gemini production render.

## Audio behavior

- Narration is required and remains the duration master.
- The audio pipeline runs for every narration-led video and automatically adds restrained scene-action SFX when the scene plan specifies an audible action, even when music is off.
- Built-in Foley effects (paper/page turn, object placement, footsteps, door creak) are procedural approximations, not recorded field samples.
- Background music is OFF by default. The user selects one of four moods when desired: Documentary, Tension, Calm, or Inspiring.
