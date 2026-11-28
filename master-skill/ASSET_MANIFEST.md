# SparkEdge Studio — Asset Manifest

This manifest records the separate branding package created after the original working Skill. The logo was not part of the original Skill; it is a later brand addition. The newly supplied brand master is immutable.

## Newly created brand identity files (Dropbox source: `/sparkedge_branding_v1/`)

- `logo/SPARKEDGE_MASTER_ORIGINAL.png` — master source; 156,704 bytes in Dropbox; preserve byte-for-byte.
- `logo/SPARKEDGE_MASTER_TRIMMED.png` — supplied trimmed variant; 116,062 bytes.
- `logo/SPARKEDGE_WORDMARK.png` — supplied wordmark; 62,975 bytes.
- `logo/SPARKEDGE_LIGHTNING_ICON.png` — supplied icon; 49,852 bytes.
- `watermark/SPARKEDGE_ICON_WATERMARK_256.png` — icon watermark; 22,111 bytes.
- `watermark/SPARKEDGE_WATERMARK_420.png` — wordmark watermark; 77,590 bytes.
- `previews/logo_on_dark.jpg`, `previews/logo_on_light.jpg` — reference previews only; not production logo sources.

## Animation / video files supplied separately

- `/SPARKEDGE_ELECTRIC_LOGO_REVEAL_PREVIEW-1.gif` — 873,175 bytes; explicitly named preview; do not silently promote it to final intro.
- `/Gemini_Generated_Gif_npeunnpeunnpeunn.gif` — 1,911,538 bytes; supplied animation; inspect its actual frames and verify role before assigning it to intro/outro.
- `/video_20261128_000538.mp4` — 43,535,703 bytes; supplied MP4; role (intro, outro, or reusable footage) is not yet verified.

## Binary transfer status

The six PNGs are in `/sparkedge_branding_v1/`; the two GIFs and MP4 are in the Dropbox root. These are user-supplied generated brand assets added after the original Skill, not assets inherited from the original Skill.

Dropbox metadata was re-checked on 2026-11-28 for all six logo/wordmark/watermark PNGs above; all six are downloadable PNG files and their exact source sizes are recorded. Their binary contents have **not** yet been committed to GitHub. The available temporary-download route returned URLs, but the working container could not resolve the Dropbox download host, so no placeholder or reconstructed logo file was created. Keep the original Dropbox files as the source of truth until a verified binary transfer succeeds.

## Integration rule

At render time, copy only verified, role-approved assets into the project-local `branding/` folder (or use an already mounted Dropbox folder). Do not assume a Gemini runtime can access the connected Dropbox account directly. If binary assets are unavailable in the runtime, skip branding overlays and render the base video; report the missing filenames instead of creating substitutes.

Keep source files unchanged. Copy approved binary assets into the final package only after their exact role and integrity are verified. If an animation is unavailable but the verified static master logo is staged, use the static logo. If no approved logo binary is staged in the active runtime, skip branding and report the missing asset. Never substitute a newly generated or recolored logo.

## Branding module integration (Part 3)

- Added `master-skill/BRANDING_MODULE.md`: standalone workflow, source-of-truth asset roles, animation approval gate, project staging layout, render command and QA checklist.
- Added `master-skill/brand_config.example.json`: safe default with watermark disabled and no animations.
- Linked the guide/config from the Master Skill and scripts README.
- Existing `scripts/brand_overlay.py` remains the implementation; it composites optional PNG watermark and explicitly approved GIF/MP4 windows after the base render, ignores animation audio, and verifies duration/resolution/audio codec.
- Synthetic regression coverage exists in `scripts/test_regression_suite.py` for watermark plus two approved synthetic MP4 animation windows. This does **not** validate the actual Dropbox artwork or the actual Dropbox GIF/MP4 files.
- Actual binary transfer, visual inspection of the supplied animations, and Gemini runtime verification remain pending.

## Media intake improvements (Part 4)

- Updated `scripts/media_intake.py` to apply EXIF orientation to still images and preserve complete image frames in thumbnails/contact sheets (letterboxing rather than center-cropping).
- Inventory now separates supported media processing failures (`error_count`) from unsupported extensions (`ignored_count`, `ignored_files`).
- Extended `scripts/test_regression_suite.py` with synthetic tall-image edge-marker checks and unsupported-file reporting assertions.
- Automated semantic scene selection remains an active multimodal-model task after contact-sheet inspection; the Python helper does not claim to understand scene meaning. Continuous subject tracking is not implemented.
- GitHub Actions run [46158059572](https://github.com/umaramroha/Spark-edge-studio-skills-/actions/runs/46158059572) completed successfully for the Part 4 code/docs commits. Actual Gemini runtime verification and inspection of the user's Dropbox-supplied animation/video binaries remain outstanding.

## Production workflow integration (Part 5)

- Added `master-skill/PRODUCTION_WORKFLOW.md` as the single end-to-end runbook: project layout, runtime preflight, media intake, scene/timing preparation, audio policy, render command, optional branding, QA and delivery.
- Linked the runbook from the Master Skill and scripts README.
- Corrected stale documentation that said moving-video compositing was not implemented; the current renderer accepts `media_clips.json` and composites moving clips, with static per-segment focal coordinates.
- Clarified that continuous subject tracking is not implemented and that moving-video/branding still need a real Gemini runtime end-to-end check.
- Clarified that `audio_pipeline.py` creates procedural music on every run; it must not be used when music is off. Narration-only renders use narration directly; SFX-only renders use `audio_engine.py` without a music file.
- GitHub Actions run [46159704575](https://github.com/umaramroha/Spark-edge-studio-skills-/actions/runs/46159704575) completed successfully: dependency installation, Python compilation and the full synthetic regression suite all passed. It ran on commit `92f898a`; the later `7a45906` manifest-only update was not part of that run.
- No original Skill files were changed. `original/SKILL.md` remains the immutable source.

## Final verification status (Part 6)

- Latest verified original Skill blob SHA: `d15e1562a4a613961039f4bfe328eb44b5a9a65d` (14,097 characters); unchanged.
- The Part 6 closing verification was completed on commit `b4b13cb4825b6d9963015ffdc27d9ce50d6fdf21`; workflow run [46160034060](https://github.com/umaramroha/Spark-edge-studio-skills-/actions/runs/46160034060) passed all steps.
- The regression workflow runs for Master Skill Markdown/JSON and script changes, so documentation/configuration edits receive automated checks.
- Outstanding external/runtime work: verified transfer and visual inspection of actual Dropbox PNG/GIF/MP4 binaries; end-to-end execution inside the user's Gemini skill runtime; install/real project render test there. These cannot be truthfully marked complete from GitHub synthetic tests alone.


## Follow-up repository audit corrections (2026-11-28)

- Replaced the Latin-only alias in the main caption pipeline with a mixed-script renderer using Noto Sans Devanagari and Pillow RAQM; retained the explicit Latin-only renderer for callers that need it.
- Promoted Devanagari/mixed-script timing into `scripts/hindi_timing.py` and corrected comma/full-stop/danda punctuation handling.
- Updated caption word weighting and sentence-stop handling for Devanagari.
- Clamped SFX/audio mix duration to the measured narration duration; longer cue metadata and SFX tails cannot extend the mix.
- Added finite-number, timeline and source-media duration validation. Out-of-range selected clips now fail clearly instead of being silently shortened.
- Added regression coverage for main-pipeline Devanagari/mixed captions, Hindi timing punctuation, audio-duration clamping, and invalid clip ranges. Synthetic render test is explicitly not labelled as Gemini runtime E2E.
- Updated source package counts (169 staged, 68 not staged), corrected inventory documentation, and added `THIRD_PARTY_NOTICES.md` with the full upstream MIT notice.
- GitHub Actions run [46165692859](https://github.com/umaramroha/Spark-edge-studio-skills-/actions/runs/46165692859) passed on code commit `61fb3d3dc0cb06858f63d565dccf3ee64250974f`, including dependency/font checks, compilation and the expanded regression suite. Subsequent edits are documentation-only and trigger their own CI run.
- Actual Gemini runtime and Dropbox binary inspection remain external verification gates.
