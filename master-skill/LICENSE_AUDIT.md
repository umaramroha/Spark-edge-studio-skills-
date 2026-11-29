# Part 5C — License and Attribution Audit

**Audit date:** 2026-11-29  
**Scope:** supported `master-skill/` package, user-supplied source staging, branding assets, and dependency declarations.  
**Purpose:** record what is licensed, what is merely user-supplied, and what must not be redistributed or represented as cleared without further evidence. This is a technical inventory, not legal advice.

## Executive result

The supported Master Skill has one identified third-party code adaptation: the caption implementation adapted from the Cinematic Film source. Its MIT copyright and permission notice is present both in the preserved source package and in `master-skill/THIRD_PARTY_NOTICES.md`.

The Faceless Shorts source package is staged separately and its README describes its code as original/free to use in videos, but the staged folder has no root `LICENSE` or `NOTICE` file. That wording does not establish software redistribution/modification rights. The Master Skill uses selected style and production concepts, not its renderer or bundled vendor code. The staged source must remain clearly marked as reference material until its licence/ownership is confirmed.

No blanket MIT, Apache or other open-source licence is asserted for the user-supplied SparkEdge Skill, logo, branding media or other user-owned material.

## Additional upstream reference — read-only review complete

The user supplied https://github.com/hassancs91/claude-faceless-shorts-creator for comparison. Its public repository contains an explicit MIT License (copyright (c) 2026 Hasan Aboul Hasan), which permits use, modification and redistribution subject to retaining the copyright and permission notice. The README describes three tracks (Remotion/TSX, fal.ai generative video, and Vox-style collage), ElevenLabs word-timed narration, phone-scale frame QA, and library-first SFX/music.

**Identity check:** this is **not the same source package** currently staged at `source-packages/faceless-shorts/`. The staged package describes six styles (Deep Dive 3D, Night File 3D, Inside Out, Stick Story, Paper Atlas, Tall Tale 3D), local Kokoro voice and Whisper timing, and a headless-Chrome/FFmpeg renderer. Its files and architecture do not match the newly supplied repository's Remotion/ElevenLabs/fal.ai structure. There is therefore no evidence that the current staged package was customized from this exact GitHub repository.

**Review result:** the reference was inspected read-only and its compatible directing/workflow ideas have been selectively reflected in the existing SparkEdge Master Skill and production runbook. No code, bundled media, Remotion setup, ElevenLabs integration, fal.ai integration or Node dependencies were copied or imported. The upstream MIT notice must be retained if any of its code is reused in a future, separately approved change. Bundled media rights would still require individual review before reuse. This review does not change the separate licensing/provenance status of `source-packages/faceless-shorts/`.

## Findings

| Component | Evidence checked | Status | Handling |
|---|---|---|---|
| Cinematic Film caption adaptation | `cinematic_captions.py` identifies the upstream adaptation; source `LICENSE` and reproduced notice both contain MIT text and copyright (c) 2026 exploraX | **PASS** | Keep both notices with any distribution containing the adapted code |
| Cinematic Film Skia engine | Source package has its own MIT licence; Master Skill dependency contract explicitly excludes Skia from the supported runtime | **PASS — excluded** | Do not imply Skia is part of the Master Skill |
| Faceless Shorts code staging | README says code/stories/drawings/sound are original and free to use in videos; no root `LICENSE` or `NOTICE` file found at staged package root | **RESTRICTED / UNVERIFIED** | Keep separate; do not copy, repackage or redistribute beyond the user's authorised project until a licence/ownership basis is confirmed |
| Faceless Shorts style concepts | Feature integration records selected style-direction and production principles; no Faceless renderer is in the Master Skill path | **PASS — concepts only** | Attribute as user-supplied reference; do not claim code reuse |
| Faceless Shorts Inter font | README names SIL Open Font License 1.1; binary font files were among the assets intentionally not imported | **NOT BUNDLED** | Do not add font binaries without the exact OFL notice and font-specific reserved-name/notice review |
| Faceless voice/model packages | README mentions Kokoro-82M, kokoro-onnx, faster-whisper and Whisper small.en; these are not in the supported Master Skill dependency manifest | **NOT BUNDLED** | No model or package licence is implied by the Master Skill |
| Master Skill Python dependencies | `requirements.txt` pins NumPy, Pillow, SciPy and fontTools; code is installed from package distributions, not vendored | **PASS — external deps** | Keep dependency manifest; rely on each distribution's licence metadata/notices |
| System fonts | Supported path resolves system Noto Sans and Noto Sans Devanagari; no font binaries are committed in the Master Skill assets | **NOT BUNDLED** | OS/package licences apply; do not copy font files into the Skill |
| SparkEdge logo/branding | User supplied the original logo, PNG variants and four approved motion assets; no separate third-party licence file was supplied | **USER-SUPPLIED / RIGHTS NOT INDEPENDENTLY VERIFIED** | Use only as directed by the user; preserve originals; do not call them open-source |
| Original SparkEdge Skill | Preserved at `original/SKILL.md`; user-supplied | **USER-SUPPLIED** | Preserve unchanged; no third-party licence is asserted |
| Procedural SFX/music | SparkEdge scripts synthesize sounds/music from code; no sample library is bundled | **PASS — original synthesis path** | Keep it distinct from any later user-provided or licensed audio |

## Distribution boundary

- `master-skill/` is the supported Skill package. Include `THIRD_PARTY_NOTICES.md` whenever distributing the adapted caption code.
- `source-packages/cinematic-skill/` and `source-packages/faceless-shorts/` are preserved source/reference packages, not runtime dependencies of the supported Master Skill.
- Do not use the Faceless README's “free to use in your videos” sentence as permission to redistribute its source code or bundled assets.
- The Faceless source staging contains intentionally omitted vendor and binary assets. Their upstream notices must be reviewed before any later import; do not treat an omitted vendor file as licence-cleared merely because the upstream README names a general licence.
- User-supplied brand assets and original Skill content are not granted an open-source licence by this audit.

## Verification checklist

- [x] Confirmed Cinematic Film source MIT licence file.
- [x] Confirmed the adapted caption module identifies its upstream source.
- [x] Confirmed the Master Skill third-party notice reproduces the MIT copyright and permission terms.
- [x] Confirmed Faceless README's stated font/model/dependency licence references.
- [x] Confirmed Faceless staged root has no `LICENSE` or `NOTICE` file.
- [x] Confirmed the supported Master Skill dependency manifest does not include Faceless voice/model packages or Skia.
- [x] Clarified that the supported Master Skill uses Faceless style/workflow concepts only, not its renderer/vendor code.
- [x] Completed the separate GitHub reference review as read-only; selectively adapted workflow ideas without copying code, media or runtime dependencies.
- [ ] Obtain and verify the Faceless source code licence/ownership basis before further redistribution or copying its code/assets.
- [ ] Independently verify rights to user-supplied logo/animation files if they are not wholly owned/controlled by the user.

## Final status

**Part 5C documentation corrections are complete. The separate GitHub reference review for Part 5D is complete as a read-only, concepts-only review.** The distinct staged Faceless source package remains a restricted/unverified licensing item. The supported Master Skill's identified code adaptation has its required MIT notice. This audit does not certify rights in user-supplied source/brand materials or grant permission to redistribute them.
