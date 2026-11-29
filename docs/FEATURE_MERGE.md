# SparkEdge Master Skill — Feature Merge Record

Updated: 2026-11-29 (documentation status reconciliation)

## Sources compared

| Source | What was inspected | Decision |
|---|---|---|
| Original SparkEdge Skill | Existing working baseline and 15 scripts already copied into `master-skill/scripts/` | Preserve as the foundation; no engine rewrite |
| `cinematic-skill-main.zip` | Extracted text inventory, Cinematic Film Skill, story/research guidance, image-rights guidance, performance/render guidance | Adopt directing and story rules only; do not import the Skia engine or landscape render pipeline |
| `sparkedge-studio-gemini.zip` | Extracted text, merged Skill, audio/timing rules, Inside Out and Deep Dive style manuals, notebook/audio guidance | Use as primary compatibility and runtime guidance |
| `sparkedge-studio 2.zip` | Extracted text, upgraded Master Skill, style routing, Notebook recipe, retention/packaging guidance | Adopt compatible routing/retention/continuity ideas; keep original renderers |
| `faceless-shorts-skill.zip` | Direct text extraction was blocked because the archive is 10.9 MB and Dropbox text extraction supports 5 MB max; overlapping style manuals and feature notes were available in the Gemini package | Do not claim full archive extraction. Use only the already-visible feature documentation; defer uninspected code |

## Features integrated into Master Skill

- Cinematic story direction: one visual hero per narration line, coherent visual world, restrained camera movement, factual source notes, chronology discipline, document recreation labels and no fabricated evidence.
- Faceless Shorts direction: hook → escalation → explanation/myth correction → payoff; conversational Hindi/Hinglish narration; natural cuts around 1.5–3.5 seconds; concise caption chunks; visual/character/prop continuity.
- Style routing guidance for Notebook, Inside Out, Stick Story, Paper Atlas, Night File and Tall Tale, while treating 3D renderers as optional until dependencies and a short render are verified.
- Safe fallback to the existing SparkEdge renderer or verified Pillow/NumPy/FFmpeg workflow.
- Gemini audio rule: music off by default; music only on explicit request. SFX are selective, not automatic decoration. Preserve full narration duration.
- Supplied/generated moving-clip compositing is implemented and covered by synthetic regression tests, but remains unverified in the actual Gemini runtime; semantic scene selection is performed by the active multimodal model and continuous subject tracking is not implemented.

## Explicitly excluded / gated

- Cinematic Film's Skia engine and Wikimedia downloader: incompatible with the previously audited runtime/network restrictions and landscape-first composition.
- Imported Playwright/Chromium/Three.js/3D capture paths: not required; use only after runtime/dependency checks and a successful short render.
- English-only Whisper/Kokoro assumptions, unverified Hindi voice quotas, and YouTube upload automation: not imported.
- Automated semantic clip selection and continuous subject tracking: not implemented by the Python helpers; model-assisted selection is required after contact-sheet inspection.
- This text-only feature-merge step did not add fonts or binary brand assets. The six static PNGs and four current approved motion assets were subsequently committed separately under `master-skill/assets/`; see the current Asset Manifest and branding READMEs.

## Verification status

- GitHub Master Skill text updated and committed.
- This is a documentation/workflow integration, not proof that every referenced visual style engine runs in Gemini.
- Full faceless ZIP extraction and actual Gemini end-to-end runtime verification remain outstanding. The four approved motion assets have since been committed and assigned roles; repository metadata probes do not replace final visual/sound QA.
