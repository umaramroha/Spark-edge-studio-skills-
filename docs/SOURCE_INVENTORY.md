# Source Inventory — Verified Repository State

Last reconciled: 2026-11-29 against GitHub `main`.

## Preserved baseline

- Original user-supplied Skill: `original/SKILL.md`.
- It remains a separate, immutable baseline. Do not overwrite it while updating the consolidated Master Skill.

## Dropbox packages and assets

The supplied Dropbox archives and extracted folders remain the source of truth. The repository keeps the original Faceless Shorts ZIP backup. Dropbox originals must not be deleted or renamed as part of this project.

Brand assets are separately inventoried in [the Asset Manifest](../master-skill/ASSET_MANIFEST.md). All six static PNGs and four currently approved motion assets are now committed under `master-skill/assets/`; repository-level source-integrity/metadata checks are documented. Final rendered visual/sound review and Gemini runtime verification remain pending.

## Current source staging

See [IMPORT_STATUS.md](../source-packages/IMPORT_STATUS.md) for the path-by-path counts and exact missing-file categories.

- Faceless Shorts: 124 source files staged.
- Cinematic Skill: 45 source files staged.
- Total: 169 source files staged.
- Not staged: 68 files (45 vendored Three.js files, 18 binary fonts/images, and 5 Cinematic Skill files).

This is a selective source import, not a complete byte-for-byte mirror of the Dropbox source-package folders. The 68 unstaged files are source-package vendor/binary/Cinematic reference files, not the separately committed SparkEdge brand assets. The remaining vendor render paths are not verified for Gemini. Keep Dropbox originals and the root ZIP backup.

## Current integration state

- `master-skill/SKILL.md` is the consolidated production Skill; `original/SKILL.md` remains untouched.
- The main caption pipeline now uses a dual-font renderer: Noto Sans Devanagari + Pillow RAQM for Hindi and Noto Sans for Latin runs.
- The production `scripts/hindi_timing.py` supports Devanagari, Roman Hinglish and mixed-script input. Word timings remain estimates, not forced alignment.
- Audio mixing clamps SFX/music output to measured narration duration and rejects non-finite/out-of-range cue parameters.
- Hindi timing validates optional manual line cuts and prevents automatic pause anchors crossing later locked cuts.
- Moving-video source ranges are validated and rejected if they exceed the actual clip duration.
- Branding remains an optional layer. The six PNGs and four approved motion assets are present in GitHub; final rendered visual/sound inspection and Gemini runtime integration remain pending.
- GitHub regression tests validate synthetic workflows only; actual Gemini runtime execution is still pending.

## Outstanding work — do not mark complete prematurely

1. Verify the active Gemini runtime has Python dependencies, FFmpeg/ffprobe, Noto Sans Devanagari and Pillow RAQM.
2. Copy the committed approved brand binaries into the active Gemini project through a verified path, then inspect their use in the final render; preserve the original master logo byte-for-byte.
3. Perform one controlled short end-to-end render inside the actual Gemini Skill runtime. Do not spend the user's remaining video generations on previews.
4. Inspect final audio, captions, selected footage, logo integrity, frame continuity and full narration duration.
5. Decide separately whether any of the 68 unstaged source files are needed; do not install vendor renderers or run external download scripts without compatibility review and approval.
