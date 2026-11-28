# Source Package Import Status

Last verified: 2026-11-28

## Dropbox originals

- Faceless Shorts extracted folder: `/faceless-shorts-skill/faceless-shorts/` (187 files; 16,736,685 bytes).
- Cinematic Skill extracted folder: `/cinematic-skill-main/cinematic-skill-main/` (50 files; 2,194,892 bytes).
- The original Faceless ZIP is also retained at the repository root as `faceless-shorts-skill.zip`.

## GitHub source staging

- `source-packages/faceless-shorts/`: 122 text/source files imported and verified.
  - Main Skill and README; all six STYLE.md guides.
  - Shared setup/voice/word scripts.
  - Deep Dive example renderer, timing/caption modules and capture/mix tools.
  - Stick Story example renderer modules, timing/captions, sheet and shot layout.
  - Tall Tale shot layout, renderer core (props, toon, world, engine), timing/captions, scene entry points and narration data (lines, words, cues).
  - Night File 3D scene modules (shots, kit, sets3d, engine, captions, timing, sheet, main, human, SDF, board) and cue data.
  - Inside Out scene modules (shots, kit, timing, captions, main), script and narration data (lines, words, cues), capture/mix workflow.
  - Paper Atlas scene modules (shots, kit, timing, sheet, main, captions), script, narration data and capture/mix workflow.
  - Night File word/narration text data.
  - Paper Atlas scene modules (shots, kit, timing, sheet, main, captions) and narration data (lines, words, cues).
  - Deep Dive narration data (lines, words, cues).
  - Stick Story narration data, script, capture and mix workflow files.
  - Example HTML/sheet entry points, text word assets, and remaining Tall Tale, Night File, Inside Out and Paper Atlas shared helper modules.
- `source-packages/cinematic-skill/`: 45 text/source files imported and verified.
  - Main Skill, README, prompt, changelog, requirements and install script.
  - Six reference documents.
  - Cinematic rendering, narration, captions, audio, asset and map scripts.
  - Template and Wright Flyer example project text files.
  - Plugin manifests, test and GitHub workflow.
  - MIT license retained.

Total staged source files: 167 (122 Faceless Shorts + 45 Cinematic Skill), excluding this status report.

## Not yet imported

The GitHub staging folders are **not byte-for-byte copies** of the extracted Dropbox folders. Remaining items include binary assets (style-sheet images, fonts, example images), bundled Three.js/vendor files, and additional per-style example source/data files. These remain in Dropbox; do not delete the Dropbox originals or the root ZIP backup.

## Compatibility and safety

- Faceless setup expects Node.js 22+, Chrome, FFmpeg, Python 3.10+ and downloads about 0.9 GB of voice/transcription models. Its default Whisper `small.en` path is not a verified Hindi alignment solution.
- The 3D styles use Three.js and headless Chrome capture; separate dependency and render tests are required.
- The self-test deletes its own `$HOME/faceless-shorts/_selftest` directory. Never point it at user project data.
- Cinematic Film uses a Skia-based engine with landscape-oriented examples. It is reference/source material, not an activated SparkEdge 9:16 renderer.
- Do not run install scripts, network downloaders, or package installers in the restricted Gemini workflow without a separate compatibility review and approval.
- Preserve the SparkEdge Master Skill's existing renderer, Hindi/Hinglish workflow, audio-duration rule, music-off default, and no-preview delivery workflow.

## Next

1. Import remaining per-style source/data files and assets only through a verified safe transfer path.
2. Audit remaining per-style engines for dependencies, execution assumptions, aspect ratio, rights/licensing and audio timing.
3. Integrate only compatible directing and production features into `master-skill/SKILL.md`; do not replace its working foundation.
4. Run controlled tests before marking any imported renderer as available.
