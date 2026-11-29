# SparkEdge Studio — Asset Manifest

This manifest records the separate branding package created after the original working Skill. The logo was not part of the original Skill; it is a later brand addition. The newly supplied brand master is immutable.

**Phase status (2026-11-29):** The dated Part 3/5/6 labels below refer to earlier repository-audit milestones. Under the current six-part plan, Part 5 (5A–5E) is complete. Part 6 final independent verification is now underway; actual Gemini runtime execution and final rendered-video visual/audio review remain open until those tests are completed.

## Newly created brand identity files (Dropbox source: `/sparkedge_branding_v1/`)

- `logo/SPARKEDGE_MASTER_ORIGINAL.png` — master source; 156,704 bytes in Dropbox; preserve byte-for-byte.
- `logo/SPARKEDGE_MASTER_TRIMMED.png` — supplied trimmed variant; 116,062 bytes.
- `logo/SPARKEDGE_WORDMARK.png` — supplied wordmark; 62,975 bytes.
- `logo/SPARKEDGE_LIGHTNING_ICON.png` — supplied icon; 49,852 bytes.
- `watermark/SPARKEDGE_ICON_WATERMARK_256.png` — icon watermark; 22,111 bytes.
- `watermark/SPARKEDGE_WATERMARK_420.png` — wordmark watermark; 77,590 bytes.
- `previews/logo_on_dark.jpg`, `previews/logo_on_light.jpg` — reference previews only; not production logo sources.

## Superseded / rejected animation candidates (historical Dropbox inventory)

- `/SPARKEDGE_ELECTRIC_LOGO_REVEAL_PREVIEW-1.gif` — rejected by the user; never use.
- `/Gemini_Generated_Gif_npeunnpeunnpeunn.gif` — superseded interim selection; do not use in place of the current approved square GIF.
- `/video_20261128_000538.mp4` — superseded interim selection; do not use in place of the current approved square MP4 or 9:16 intro/outro.

## Pinned Dropbox content hashes

The following exact Dropbox content hashes and byte sizes were retrieved on 2026-11-28. The complete machine-readable list is in [`brand_assets_manifest.example.json`](brand_assets_manifest.example.json). Use `scripts/verify_brand_assets.py` after staging files; it uses Dropbox's block-based content-hash algorithm, not ordinary whole-file SHA-256.

| Asset | Bytes | Dropbox content hash |
|---|---:|---|
| SPARKEDGE_MASTER_ORIGINAL.png | 156,704 | `4ba213718e83d4d1b7bf308921fd42a246efb586d3135e662aae0fdf1325c5b8` |
| SPARKEDGE_MASTER_TRIMMED.png | 116,062 | `34bba06b6accdb6908b263a4762e76df0dae2e568df9f87febb379f0408e1eef` |
| SPARKEDGE_LIGHTNING_ICON.png | 49,852 | `547ec2e9f77cc584d01feb81f87089175d2d117dc14bb07f053f7c2499ff5d58` |
| SPARKEDGE_WORDMARK.png | 62,975 | `e76673fbf2979632e113c62a2de24656ec27f17bda73b967c921764210dbeb0e` |
| SPARKEDGE_WATERMARK_420.png | 77,590 | `cd05d3e2129a82e2202ebd7f0b5aef176a8536c073fda6f87f8d253d683ba5c2` |
| SPARKEDGE_ICON_WATERMARK_256.png | 22,111 | `c8b1f625b16492982cfc273286e382a2eb8688cae4b3e7d3adbf8178e834ad40` |
| SPARKEDGE_ELECTRIC_LOGO_REVEAL_PREVIEW-1.gif | 873,175 | `bc59d7272104bf75d21654691d5eec9bd0d278d03b24d7028860b8fca9b7a322` |
| Gemini_Generated_Gif_npeunnpeunnpeunn.gif | 1,911,538 | `cd2c2a9a2de12bf59eb4b435ba37d7bfbdad2a8510bcc72cebf5efcd9e06e89f` |
| video_20261128_000538.mp4 | 43,535,703 | `241a9aa5277275393e3d404f04364b1f631bd76f00caf12b5a20ee55ee1ea0fc` |

## Historical binary-transfer snapshot (2026-11-28)

The six PNGs are in `/sparkedge_branding_v1/`; the two GIFs and MP4 are in the Dropbox root. These are user-supplied generated brand assets added after the original Skill, not assets inherited from the original Skill.

At the time of this 2026-11-28 snapshot, the six PNGs had been verified in Dropbox but had not yet been committed to GitHub because the temporary-download route was unavailable. This is a historical status and is superseded by the current repository status at the end of this manifest. No placeholder or reconstructed logo file was created; the original Dropbox files remain preserved as source archives.

## Integration rule

At render time, copy only verified, role-approved assets into the project-local `branding/` folder (or use an already mounted Dropbox folder). Do not assume a Gemini runtime can access the connected Dropbox account directly. If binary assets are unavailable in the runtime, skip branding overlays and render the base video; report the missing filenames instead of creating substitutes.

Keep source files unchanged. Copy approved binary assets into the final package only after their exact role and integrity are verified. If an animation is unavailable but the verified static master logo is staged, use the static logo. If no approved logo binary is staged in the active runtime, skip branding and report the missing asset. Never substitute a newly generated or recolored logo.

## Historical branding module integration note (previous phase numbering)

- Added `master-skill/BRANDING_MODULE.md`: standalone workflow, source-of-truth asset roles, animation approval gate, project staging layout, render command and QA checklist.
- Added `master-skill/brand_config.example.json`: safe default with watermark disabled and no animations.
- Linked the guide/config from the Master Skill and scripts README.
- Existing `scripts/brand_overlay.py` remains the implementation; it composites optional PNG watermark and explicitly approved GIF/MP4 windows after the base render, ignores animation audio, and verifies duration/resolution/audio codec.
- Synthetic regression coverage exists in `scripts/test_regression_suite.py` for watermark plus two approved synthetic MP4 animation windows. This does **not** validate the actual Dropbox artwork or the actual Dropbox GIF/MP4 files.
- At the time of this 2026-11-28 integration note, binary transfer and motion-asset inspection were pending. The approved assets were subsequently committed to GitHub; final rendered visual/sound review and Gemini runtime verification remain pending.

## Media intake improvements (Part 4)

- Updated `scripts/media_intake.py` to apply EXIF orientation to still images and preserve complete image frames in thumbnails/contact sheets (letterboxing rather than center-cropping).
- Inventory now separates supported media processing failures (`error_count`) from unsupported extensions (`ignored_count`, `ignored_files`).
- Extended `scripts/test_regression_suite.py` with synthetic tall-image edge-marker checks and unsupported-file reporting assertions.
- Automated semantic scene selection remains an active multimodal-model task after contact-sheet inspection; the Python helper does not claim to understand scene meaning. Continuous subject tracking is not implemented.
- GitHub Actions run [46158059572](https://github.com/umaramroha/Spark-edge-studio-skills-/actions/runs/46158059572) completed successfully for the Part 4 code/docs commits. At that time, Gemini runtime verification and inspection of the user's Dropbox-supplied animation/video binaries remained outstanding; later asset uploads and metadata checks are recorded in the current status below.

## Historical production workflow integration note (previous phase numbering)

- Added `master-skill/PRODUCTION_WORKFLOW.md` as the single end-to-end runbook: project layout, runtime preflight, media intake, scene/timing preparation, audio policy, render command, optional branding, QA and delivery.
- Linked the runbook from the Master Skill and scripts README.
- Corrected stale documentation that said moving-video compositing was not implemented; the current renderer accepts `media_clips.json` and composites moving clips, with static per-segment focal coordinates.
- Clarified that continuous subject tracking is not implemented and that moving-video/branding still need a real Gemini runtime end-to-end check.
- Clarified that `audio_pipeline.py` creates procedural music on every run; it must not be used when music is off. Narration-only renders use narration directly; SFX-only renders use `audio_engine.py` without a music file.
- GitHub Actions run [46159704575](https://github.com/umaramroha/Spark-edge-studio-skills-/actions/runs/46159704575) completed successfully: dependency installation, Python compilation and the full synthetic regression suite all passed. It ran on commit `92f898a`; the later `7a45906` manifest-only update was not part of that run.
- No original Skill files were changed. `original/SKILL.md` remains the immutable source.

## Historical final-verification snapshot (previous phase numbering)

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
- Added regression coverage for main-pipeline Devanagari/mixed captions and glyph pixels, Hindi timing/manual cuts, audio-duration and SFX cue validation, invalid clip ranges, and Dropbox asset hash/tamper/path checks. Synthetic renders are explicitly not labelled as Gemini runtime E2E.
- Added `verify_brand_assets.py` and pinned Dropbox content hashes for the six PNGs and the earlier candidate assets. At the time of this 2026-11-28 note, the originals were not yet staged in GitHub; the six PNGs and four later-approved motion assets were committed afterward.
- Updated source package counts (169 staged, 68 not staged), corrected inventory documentation, and added `THIRD_PARTY_NOTICES.md` with the full upstream MIT notice.
- GitHub Actions run [46165692859](https://github.com/umaramroha/Spark-edge-studio-skills-/actions/runs/46165692859) passed on code commit `61fb3d3dc0cb06858f63d565dccf3ee64250974f`, including dependency/font checks, compilation and the expanded regression suite. Subsequent edits are documentation-only and trigger their own CI run.
- Actual Gemini runtime and Dropbox binary inspection remain external verification gates.


## Current repository status (2026-11-29)

The latest approved branding assets have since been committed under `master-skill/assets/`:

**Six static PNGs**
- `assets/logo/SPARKEDGE_MASTER_ORIGINAL.png`
- `assets/logo/SPARKEDGE_MASTER_TRIMMED.png`
- `assets/logo/SPARKEDGE_LIGHTNING_ICON.png`
- `assets/logo/SPARKEDGE_WORDMARK.png`
- `assets/watermark/SPARKEDGE_WATERMARK_420.png`
- `assets/watermark/SPARKEDGE_ICON_WATERMARK_256.png`

**Four current approved motion assets**
- `assets/branding/Sparkedge logo 1 . 1 video.mp4` — square 1:1 logo animation.
- `assets/branding/Spark edge GIF.gif` — square 1:1 animated logo.
- `assets/branding/intro for shorts.mp4` — 9:16 Shorts intro.
- `assets/branding/outro for Shorts.mp4` — 9:16 Shorts outro.

The six PNGs are checked against the pinned source manifest by `scripts/verify_brand_assets.py`. The four motion files have repository-level FFprobe metadata records in `assets/branding/README.md`; metadata checks do not constitute frame-by-frame visual or sound-quality approval. The square assets must not be stretched into 9:16 bumpers. The dedicated 9:16 intro/outro are assembled as timeline segments by `scripts/branding_timeline.py`; square GIF/MP4 logo assets may be selected as visual overlays through `scripts/brand_overlay.py`.

The approved binary files are present in GitHub, but they still need to be copied into the active Gemini project workspace through a verified path when a production job runs. Final visual/sound review of a finished branded render and actual Gemini end-to-end verification remain Part 6 tasks. `original/SKILL.md` remains unchanged.
