# SparkEdge Studio — Selective Feature Integration

## Decision

The original SparkEdge workflow remains the primary production path. The supplied Cinematic Film, Gemini SparkEdge, and upgraded SparkEdge bundles are treated as source references, not as instructions to replace the working engine wholesale.

## Features selected for the Master Skill

| Source | Useful capability | Integration decision |
|---|---|---|
| Cinematic Film | One visual hero per narration line | Added as scene-direction rule |
| Cinematic Film | Continuous-feeling camera, spotlight and coherent visual world | Added as optional direction; rendered through a verified available engine, not mandatory Skia |
| Cinematic Film | Cards, photos, maps, documents, counters, stamps and routes | Added to cinematic board vocabulary |
| Cinematic Film | Story shapes, cold open, forward chronology, hook payoff | Added as optional documentary/story framework |
| Cinematic Film | Beat planning and factual notes | Added to internal scene/fact planning and evidence ledger |
| Cinematic Film | Credits and rights tracking | Added to asset/evidence ledger |
| Cinematic Film | Sound cues, ducking, captions and SRT | Kept as optional delivery/audio enhancements, using verified existing scripts |
| Gemini SparkEdge | Audio is duration master; pause-aware cuts | Preserved as hard rule |
| Gemini SparkEdge | Existing Classic + Notebook + 2D styles | Retained in style director, with runtime checks |
| Gemini SparkEdge | Roman Hinglish and Hindi/Devanagari awareness | Kept; Devanagari uses a separate verified font/render path |
| Gemini SparkEdge | User-owned images only for Notebook style | Added as a source restriction unless Gemini image generation is explicitly requested |
| Upgraded SparkEdge | Shorts hook, retention, safe-zone and packaging | Added as optional retention and delivery improvements |
| Upgraded SparkEdge | Procedural music/SFX | Kept optional, restrained and below narration |

## Extra features added

1. Hook-to-payoff story structure with optional loop-ready ending.
2. Scene continuity sheet for character/subject, props, palette, lighting and camera consistency.
3. Evidence and asset ledger for claims, sources, image origins, rights and scene usage.
4. Caption intelligence for Devanagari Hindi, Roman Hinglish and mixed-script content.
5. Smart sound restraint: no compulsory music; action-matched SFX; original or licensed audio only.
6. Safe fallback ladder so an unavailable style does not break the whole production.
7. Notebook/Binder-Page recipe preserving the page, props, typography and transition language without forcing its original dependencies.

## Deliberately not imported

- The Cinematic Film Skia engine as a required or primary renderer.
- Node 22+ JavaScript capture examples when the previously audited Gemini runtime was Node 18.20.4.
- Playwright or GPU-dependent 3D engines as mandatory dependencies.
- The Cinematic default 16:9 composition as a 9:16 output path.
- Character-count timing as exact word alignment.
- Wikimedia/archive download scripts or automatic web asset scraping in the restricted sandbox.
- Unverified font downloads, paid APIs, external services or package installations.

## Compatibility basis

The earlier Phase-0 environment report recorded Python 3.11.2, FFmpeg/ffprobe 5.1.9, Pillow 11.1.0, NumPy 2.1.3, SciPy 1.15.2, OpenCV 4.11.0 and Node 18.20.4. It reported Skia, Playwright, PyTorch and WhisperX absent. This is a historical baseline, not a guarantee about a future Gemini session; the Skill must re-check runtime availability before selecting an engine.

## User interaction

The Skill plans internally and delivers the final video when the brief is complete. It does not show routine previews or pause for routine approval. It asks one concise question only when a missing input, factual ambiguity or consequential decision genuinely blocks production.

## Test status

This file documents selected design/operating rules. It does not claim that every imported style renderer or every dependency has been run in Gemini. The existing Python scripts have been copied to the repository; end-to-end testing must occur in the actual Gemini environment before any engine is described as production-verified.
