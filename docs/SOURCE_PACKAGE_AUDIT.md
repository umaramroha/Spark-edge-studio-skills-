# Source Package Audit — Faceless Shorts + Cinematic Film

Date: 2026-11-28

## Transfer status

The extracted Dropbox packages contain 237 files in total:
- Faceless Shorts: 187 files (16,736,685 bytes).
- Cinematic Skill: 50 files (2,194,892 bytes).

GitHub source staging currently contains 169 verified source files:
- `source-packages/faceless-shorts/`: 124 files.
- `source-packages/cinematic-skill/`: 45 files.

The 169-file count excludes `source-packages/IMPORT_STATUS.md` and repository-level documentation.

This is a selective source import, **not a complete mirror** of both extracted folders. Faceless original ZIP remains at repository root. Dropbox originals must be retained.

## Faceless Shorts — useful features

- Six distinct visual directions: Deep Dive 3D, Night File 3D, Inside Out 2D, Stick Story, Paper Atlas and Tall Tale 3D.
- Natural conversational narration; split sentences into visual cuts at real pauses.
- Approx. 1.5–3.5 seconds per shot as a creative target, not a rigid rule.
- Word-synchronised captions, shot-level cue design and reusable style kits.
- Detailed continuity rules for anatomy, characters, clothing, props, lighting and caption-safe zones.
- Self-test/contact-sheet workflow and final clip checks.

### Compatibility blockers — do not run setup in the current Gemini workflow

- `setup.sh` expects Node.js 22+, Chrome, FFmpeg, Python 3.10+, installs packages and downloads roughly 0.9 GB of voice/transcription models.
- The default local voice/transcription path uses Kokoro and Whisper `small.en`; it is not a verified Hindi voice/alignment solution.
- The 3D styles use Three.js and headless Chrome capture. They require a separate runtime/dependency/render test.
- `selftest.sh` deletes its own `$HOME/faceless-shorts/_selftest` work directory before running. Never point that variable at user project data.
- The original package also contains per-style JavaScript engines, examples, fonts, style-sheet images and vendored Three.js files that have not all been imported.

## Cinematic Film — useful features

- One continuous-feeling camera journey over a single designed visual world.
- One clear visual hero per narration line.
- Visual hits timed to spoken words only when reliable timestamps exist.
- Claim/source ledger, asset credits and clear labelling of recreated documents.
- Forward chronology after an explicitly signposted cold-open jump.
- Restrained sound design, captions and phone-readable typography.
- Reusable story, film-direction, voice, performance, sound and archive references.

### Compatibility blockers — do not activate as SparkEdge renderer

- Its engine is Skia-based and needs Python 3.9+, skia-python, NumPy, Pillow and FFmpeg; SciPy is optional.
- Its default examples are landscape-oriented. SparkEdge delivery is vertical 1080×1920; a dedicated 9:16 composition and successful render test are mandatory before use.
- `install.sh`, `get_fonts.py` and `fetch_commons.py` can clone/download/install external resources. Do not run them in the restricted Gemini environment.
- The Wikimedia Commons downloader has rights checks, but each asset still needs a valid source, licence and credit review.
- The package's workflow expects several visual approval gates. SparkEdge Master Skill's no-preview/final-delivery workflow remains authoritative unless the user explicitly asks for previews.
- The MIT license is preserved in the staging folder and reproduced in `master-skill/THIRD_PARTY_NOTICES.md` so a Master Skill-only package retains the required copyright and licence notice.

## Integration decision

The Master Skill already includes the compatible directing principles and selected faceless production rules. Keep the existing SparkEdge renderer, Hindi/Hinglish timing/caption path, audio-duration master rule, music-off default, and no-preview workflow.

Do not copy the imported engines wholesale or mark them as runnable. The next safe work is a read-only code audit of remaining per-style engines and a separate 9:16 compatibility test plan. No package installation, network downloader, or renderer activation is authorised by this import.


## 2026-11-28 follow-up corrections

- The production Hindi timing script now handles Devanagari and mixed Hindi/English; word timings remain estimates, not forced alignment.
- The main caption renderer now uses RAQM shaping for Devanagari and a separate Latin font run.
- Regression coverage now exercises the main caption renderer with glyph coverage/visible-pixel checks, Hindi punctuation and manual-cut validation, narration-duration clamping, invalid SFX cues and invalid/out-of-range clip manifests.
- `master-skill/THIRD_PARTY_NOTICES.md` carries the upstream MIT notice for adapted caption code.
- SFX cue inputs now reject non-finite or unsafe duration/gain/pan values; manual Hindi cut anchors are validated and automatic pause selection cannot cross a later locked cut.
- Source counts above were reconciled against `source-packages/IMPORT_STATUS.md`; 68 files remain intentionally unstaged (45 vendor files, 18 binary assets, and 5 Cinematic Skill files).
