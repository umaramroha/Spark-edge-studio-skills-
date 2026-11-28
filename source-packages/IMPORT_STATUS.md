# Source Package Import Status

Last verified: 2026-11-28

## Dropbox originals

- Faceless Shorts extracted folder: `/faceless-shorts-skill/faceless-shorts/` (187 files; 16,736,685 bytes).
- Cinematic Skill extracted folder: `/cinematic-skill-main/cinematic-skill-main/` (50 files; 2,194,892 bytes).
- The original Faceless ZIP is also retained at the repository root as `faceless-shorts-skill.zip`.

## GitHub source staging

- `source-packages/faceless-shorts/`: 30 files imported and verified.
  - Main Skill and README.
  - All six STYLE.md guides.
  - Shared setup/voice/word scripts.
  - Deep Dive example renderer source, timing/caption modules and capture/mix tools.
- `source-packages/cinematic-skill/`: 45 files imported and verified.
  - Main Skill, README, prompt, changelog, requirements and install script.
  - Six reference documents.
  - Cinematic rendering, narration, captions, audio, asset and map scripts.
  - Template and Wright Flyer example project text files.
  - Plugin manifests, test and GitHub workflow.
  - MIT license retained.

## Not yet imported

The GitHub staging folders are **not yet byte-for-byte copies of the extracted Dropbox folders**. The remaining items include binary assets (style-sheet images, fonts, example images), the bundled Three.js/vendor files, and additional per-style example source/data files. These remain in Dropbox; do not delete the Dropbox originals or the root ZIP backup.

The Cinematic Film source includes a separate Skia-based landscape film engine and optional network/archive asset tooling. It is preserved as source/reference material, not activated as the SparkEdge vertical renderer. Do not install its dependencies or run network downloaders in the restricted Gemini workflow without a separate compatibility review and approval.

## Next

1. Finish importing the remaining text source and binary assets where a safe binary transfer path is available.
2. Audit the scripts and examples for dependencies, execution assumptions, rights/licensing, aspect ratio and audio timing.
3. Integrate only compatible features into `master-skill/SKILL.md`, preserving the existing SparkEdge engine and Hindi/Hinglish workflow.
4. Run a controlled test before marking any imported renderer as available.
