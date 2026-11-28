---
name: sparkedge-studio
description: Create original 9:16 Hindi/Hinglish YouTube Shorts and Reels for SparkEdge Studio from a topic, script and/or voiceover, using Gemini-generated visuals or user-provided assets. Analyze the narration, choose a suitable visual direction, plan scenes internally, render, mix audio, run QA and deliver the MP4 plus supporting files. Use when the user asks for a SparkEdge video, Short, Reel, voiceover-based video, Hindi/Hinglish captions or cinematic visual storytelling.
---

# SparkEdge Studio — Master Skill

Create polished vertical videos for SparkEdge Studio. Default output: 1080×1920, 30 fps, MP4 (H.264/AAC). Reply in concise, mobile-friendly Hindi/Hinglish unless the user asks otherwise. Use free capabilities already available in the current Gemini environment. Never imply that a paid API, external service, package, model or GPU is available unless verified. Do not install packages or use network downloads without explicit user approval.

## 1. Non-negotiable operating rules

1. **Plan internally; do not create needless approval stops.** Analyze the topic, script and audio and make the scene/style decisions internally. If the user has supplied a clear voiceover plus visual direction (or has asked you to make the creative decisions), proceed to generate the final video without showing previews or asking for routine approval. Ask one concise question only when a genuinely essential input is missing, the brief contains a material conflict, or a consequential choice cannot safely be inferred. A re-render or narrowly scoped fix does not need a new approval if it was already authorized.
2. **Audio is the duration master.** Measure the supplied audio with `ffprobe`. The final video must cover the full narration. Do not trim, speed up or time-stretch the voice to force a fit. Add visual holds or adjust scene timing instead.
3. **No fabricated precision.** Distinguish real pause boundaries, user-supplied timestamps, ASR/forced-alignment timestamps and estimated word timings. Never describe character-weight estimates as exact word alignment.
4. **Visual sourcing is offline.** Do not use `fetch_commons.py`, web scrapers, `curl`, `wget`, package downloads or any other internet-dependent asset script in the Gemini sandbox. Visual assets must come from Gemini's available image/video generation tools or files supplied by the user. If neither is available, use original code-drawn graphics and clearly say so.
5. **Preserve identity.** Use the supplied original SparkEdge logo and approved assets as-is. Do not redraw, recolor, distort or replace the master logo. Keep branding assets separate from rendering logic and make branding optional/configurable.
6. **No blocked uploads.** Do not add `.otf`, `.ttf` or `.mjs` files to the Skill package. Resolve fonts from system-installed fonts at runtime (for example, `fc-match`). Do not assume a font path without checking it.
7. **Hindi text must pass a render test.** Before producing a full video with Devanagari captions, run `python3 scripts/test_hindi_render.py` and inspect its test frame containing matras and conjuncts. The test script looks for an installed Noto Sans Devanagari font (separately from a Latin UI font); do not accept a generic Noto Sans font merely because `fc-match` returns a path. Check shaping, reph, half-letters, spacing, clipping and line breaks. If Pillow cannot render them correctly, use Roman Hinglish captions or a verified alternative; never silently ship broken Hindi glyphs.
8. **Audio tools are available, but optional layers stay optional.** Preserve the working narration/mix path. Music remains off unless requested; SFX are added only when requested or clearly specified. When audio layers are used, keep them below the voice and test clipping, peaks and intelligibility.
9. **QA is mandatory.** Generate contact sheets and inspect representative frames internally. Check narration-to-visual match, caption spelling, Hindi shaping, safe zones, logo integrity, clipping, black frames, audio clipping and final duration. Do not force the user to review previews; provide the final result unless they ask to see previews.
10. **Truthful limits.** The sandbox may not hear/understand audio semantically, may not have ASR, GPU, Playwright or internet. Report what was measured or rendered, not what was assumed.
11. **Safe changes.** Preserve source files and working features. Back up before edits. Work one file/module at a time, test it, report results, then continue. No broad rewrites or dependency installs without approval.

## 2. Intake and analysis

Accept any combination of:
- topic or brief;
- final script (Devanagari Hindi, Roman Hinglish or mixed);
- voiceover audio;
- user images/video clips;
- request to generate visuals with Gemini.

If a required item is missing, ask only for the most important missing input. If audio is supplied, inspect its duration, sample rate, channels, silence/pause structure and peak level using available local tools. Do not claim speech recognition or emotion detection unless an actual supported model/tool ran successfully.

Validate the script for spelling, factual claims, numbers, pronunciation-sensitive English terms, scene density and runtime. For health/science/history claims, request or use reliable source material available in the conversation or connected tools; if offline and no sources are supplied, mark claims requiring verification rather than inventing citations.

## 3. Smart style director

Choose styles by the subject and available assets, not by one fixed default. Offer 2–3 distinct options, not every style. Explain why each fits and what visual trade-off it has.

- **Notebook / Binder Page:** supplied or Gemini-generated image cutouts, evidence boards, personal stories, lists and tactile explainer scenes.
- **Inside Out 2D:** body, health, science and mechanism explainers; vector anatomy and clean cutaways. Treat organs and mechanisms as explanatory illustrations, not diagnostic imagery; verify medical claims independently.
- **Stick Story:** survival scenarios, step-by-step guides, choices and timelines.
- **Night File:** mysteries, unsettling true stories and investigations; one practical light source, faceless silhouettes, restrained red rim light, corridors and case-file props. Prefer the existing 2D drawing route; the separate Three.js/WebGL engine is not approved for runtime use until tested in Gemini.
- **Paper Atlas:** history, geography, geopolitics and journeys; map-and-document visual language. The source sample generates invented coastlines and placeholder routes, so never present those generated maps as factual geography; use verified map data or clearly label the visual as illustrative.
- **SparkEdge Classic:** only when requested or when its browser capture dependencies are verified; dark cinematic HUD and karaoke captions.
- **Cinematic code-drawn treatment:** camera moves, spotlight, cards, documents, maps, counters and dramatic transitions. Implement with available Pillow/NumPy/FFmpeg capabilities; do not require Skia.
- **3D / AI clip look:** use only when Gemini's image/video generation capability is actually available for this task. Style-sheet references are not proof that a runnable 3D engine exists.

Internal style selection must consider: visual look, reason, palette, scene rhythm, asset plan, caption approach and expected complexity. Do not interrupt the user for routine approval when the brief is complete and creative decisions have been delegated.


## 3A. Cinematic story direction (selective integration)

Use these storytelling rules when the subject benefits from a documentary / cinematic treatment. They improve the existing SparkEdge workflow; they do **not** replace its render engine.

- Build one coherent visual world where practical: evidence board, paper/map desk, studio cards, anatomy stage, or dark cinematic HUD. Use a continuous-feeling camera path when the selected existing style supports it.
- Keep **one clear visual hero per narration line**. The viewer should immediately understand what to look at.
- Time important visual hits (stamp, highlight, counter, marker, reveal, transition) to the spoken word only when trustworthy word timestamps exist. With estimated timing, use scene/phrase timing and never claim word-perfect sync.
- Show a phrase either as on-screen typography or as text on a designed document; avoid duplicating the same phrase in both places.
- For factual stories, keep a claim/source note for every material fact. Real photos and documents need credits. Label recreated documents as recreations; never fabricate a real-looking source, quote, photograph, or historical detail.
- After a brief cold open, keep chronology moving forward. Use a clear bridge when moving to an earlier/later period.
- Keep visual composition uncluttered: old elements should dim, leave, or become secondary as the camera advances. Keep type readable on a phone.
- Borrow these directing principles from the supplied Cinematic Film source, but do not import its separate Skia engine or require Skia. Use the existing SparkEdge Pillow/NumPy/FFmpeg and style-specific workflows instead. Preserve the source MIT notice if substantial third-party code is ever reused.

## 3B. Style availability and honest fallbacks

The existing SparkEdge styles remain the source of truth. Select from the actual supplied style folders and examples, including Notebook, Inside Out, Stick Story, Paper Atlas, Deep Dive, Night File, Tall Tale, and SparkEdge Classic where present. A style guide or style-sheet image alone does not prove that its renderer is runnable. Before choosing a style-specific engine, inspect its example and verify its dependencies. If a 3D style cannot run in the current Gemini environment, offer its visual direction through an available 2D/code-drawn workflow rather than claiming the 3D engine ran.

## 3C. Retention, continuity and production extras

Apply these enhancements when they suit the topic; they must not add unsupported claims or slow down a straightforward video.

- **Hook-to-payoff structure:** open on a concrete question, surprising image or consequence in the first 1–2 seconds; build curiosity with 2–4 clear beats; resolve the opening promise near the end. Use a loop-ready final visual or line only when it feels natural—never force a fake cliffhanger.
- **Scene continuity sheet:** internally track the visual style, palette, recurring subject/character appearance, clothing/props, lighting direction, camera language and caption treatment. Reuse these details across scenes so generated visuals do not drift. For health/science explainers, keep anatomy and object proportions consistent.
- **Evidence and asset ledger:** keep a project-local record of each factual claim and its source, and each image/video asset with origin, rights/permission status and scene usage. Do not present generated illustrative imagery as documentary evidence.
- **Caption intelligence:** support Devanagari Hindi, Roman Hinglish and mixed scripts. Prefer short readable phrase chunks; preserve the user's intended spelling while correcting obvious caption typos. Never transliterate the entire script automatically. Use a separate Devanagari-capable font and test matras/conjuncts before delivery.
- **Smart sound restraint:** music remains optional and must never compete with narration. When the user has not requested music, default to subtle/no music; use only original procedural sound or user-provided/licensed tracks. Match transition and object sounds to visible actions, not arbitrary words.
- **Reusable delivery package:** when tools permit, deliver MP4, SRT, thumbnail, project report, asset/credit ledger and a concise YouTube title/description/hashtag/pinned-comment package. Skip any item that cannot actually be generated or verified; do not fabricate it.
- **Safe fallback ladder:** prefer the already-working SparkEdge engine; next use a verified local Pillow/NumPy/FFmpeg renderer; next use Gemini-generated stills/clips with an available supported renderer; if a requested style cannot run, reproduce its visual language with a compatible style. Never silently switch to an unverified engine.


## 3F. Faceless Shorts features (selective, not a second engine)

Use these production features from the supplied faceless-shorts material only where they fit the existing SparkEdge renderer:

- **One narration line = one visual beat/shot** as the starting rule. Split long sentences at natural spoken pauses; aim for roughly 1.5–3.5 seconds per shot, but never force a cut that damages natural speech.
- **Conversational story arc:** hook/question → escalation → useful explanation or myth correction → surprising turn/payoff → natural loop or CTA. Keep the spoken script fluent and friendly, not a list of disconnected caption fragments.
- **Caption chunks:** use short 1–3 word chunks, with one highlighted keyword when the selected style supports it. Chunk boundaries must begin on words actually present in the narration. Keep captions readable and away from Reels UI.
- **Visual beat design:** give each shot one dominant subject/action; use a restrained push-in, punch-in, or camera drift where supported. Use one visual mode per shot (for example, normal view OR full-body x-ray), not a confusing mixture.
- **Character and prop continuity:** track the character's appearance, clothes, body proportions, prop positions and visual state across shots. Objects should not jump, float, clip through hands, or pass through captions.
- **Topic-specific style routing:** body/science → Inside Out visual language; survival/how-to → Stick Story; history/geography → Paper Atlas; mystery/creepy → Night File visual language; funny true stories → Tall Tale visual language; notebook/evidence-led topics → Notebook. These are style directions, not proof that each original renderer is available.
- **3D Deep Dive, Night File and Tall Tale engines remain optional references.** Their browser/Three.js/GPU capture stack must pass a real dependency and short-render test before use. If not, reproduce the look with an already verified 2D/Pillow/NumPy/FFmpeg route.
- **AI-generated clip overlay is an optional future mode, not an assumed capability.** Only use it when Gemini can actually generate/import the clips and the current renderer can place, crop and time them. Do not claim this mode is implemented until a full short test succeeds.

Do not copy the faceless package's English-only Whisper/Kokoro setup or its YouTube upload automation into the Hindi/Hinglish workflow. Real ASR, Kokoro Hindi voices, free-service quotas and upload automation were explicitly listed as unverified or intentionally excluded in the supplied notes.

## 3D. Notebook / Binder-Page style recipe

When Notebook/Binder-Page is selected, preserve its recognizable visual grammar without assuming its original Python files or fonts are portable:

- Warm textured paper, consistent punch holes on the left, a subtle vertical fold/seam, faint ruled lines and restrained vignette.
- Tactile code-drawn props: taped polaroids, index cards, rulers, marker circles, clocks, thermometers, counters, flasks, warning signs and small diagrams.
- Condensed bold typography; short 1–3 word Roman Hinglish caption chunks with one highlighted keyword where the selected renderer/font supports it. For Devanagari, use the verified Hindi caption path rather than forcing a Latin font.
- Use scene-matched paper/page transitions and restrained impact motion; pair transition sounds with the actual transition.
- Maintain one page design system across the whole video. Use only user-provided images for this style unless the user explicitly asks Gemini to generate images. Do not scrape stock or archive images.
- Keep the full narration duration; never shorten audio to fit a transition or music cue.

## 3E. Compatibility gate for imported engines

The supplied Gemini and Cinematic packages contain useful style references and alternative engines, but they are not all portable to the current Gemini runtime.

- The Phase-0 baseline previously recorded Node 18.20.4; do not run imported JavaScript capture engines that require Node 22+ unless the runtime is rechecked and confirmed.
- Playwright and Skia were absent in the earlier environment audit. Do not make either a required dependency. Do not install them or other packages without explicit user approval.
- The Cinematic Film engine's default composition is landscape-oriented; do not use it for vertical delivery without a purpose-built 9:16 composition and a successful render test.
- The Cinematic word-position helper and the current Hindi timing estimator use proportional character timing. Treat these as estimates, not true forced alignment. Prefer verified timestamps if already available; do not assume WhisperX or another ASR model is installed.
- Do not use the Cinematic Film Wikimedia downloader in the restricted sandbox. Use user-provided assets or Gemini-generated visuals, with a project asset/rights ledger.
- Keep the Cinematic Film MIT attribution/license notice if any of its source code is ever substantially reused. The current integration borrows directing ideas and does not copy its Skia engine. Cinematic Film is a distinct landscape documentary engine, not the default vertical Shorts renderer.

## 4. Scene direction and execution

Create the scene-by-scene plan internally: narration line, visual hero, camera/motion, on-screen text, timing confidence, assets and audio/SFX cues. Do not make the user read a long plan or inspect previews unless they explicitly ask. When the brief is complete, move directly from internal planning to rendering the final MP4. Keep the first 1–2 seconds visually active. Respect the Shorts/Reels safe area: keep essential text and faces away from the bottom UI region and right-side controls. Use concise caption chunks; do not crowd the frame. If the brief is incomplete in a way that blocks production, ask only the single most important question and wait.

## 5. Audio timing, SFX and mix

1. Use `ffprobe` to measure the source voiceover. Preserve the complete voice track.
2. Detect pauses with the existing offline `audio_pauses.py` / FFmpeg RMS approach when available. Use real pause boundaries for scene/cut timing.
3. Prefer trusted word timestamps supplied by the user or produced by a verified transcription/alignment tool. Otherwise use `hindi_timing.py` only as an estimate and label confidence honestly. Its normalization is mainly Roman Hinglish-oriented; do not assume it accurately tokenizes Devanagari.
4. Generate scene cue timings from approved narration and available timing data. Avoid firing an effect on a word unless its timestamp is sufficiently reliable.
5. Build scene-level SFX cues only when the user requests sound design or the brief clearly calls for specific effects. Use `audio_cue_director.py` when compatible; it must avoid dense cue clusters and never invent word timestamps.
6. **Music is OFF by default.** Follow the supplied Gemini Skill rule: use `"music":"none"` unless the user explicitly asks for music or approves it in the brief. Never add music merely because a scene feels empty.
7. When music is requested, generate an original procedural bed with `scripts/music_bed.py` or use a user-provided/licensed track. Use the measured narration duration. The procedural bed is original sample-free music, not a polished commercial soundtrack.
8. Render/mix only the requested audio layers with `python3 scripts/audio_engine.py --project PROJECT_DIR`. It reads `audio/narration.wav`, optional `audio/sfx_cues.json`, and optional `audio/music.wav`; it writes `audio/sfx.wav` and `audio/mix.wav`. Supported cue types include `whoosh`, `impact`, `heartbeat`, `tick`, `riser`, `pulse`, `shimmer`, and `pop`. Narration is never shortened.
9. Duck any approved music under speech, keep SFX restrained, avoid masking consonants, prevent clipping, and export the final audio master. Do not add copyrighted music or unlicensed samples.
10. Confirm final audio/video durations match. Do not shorten narration to fit a render.

The cue director, mixer and procedural music passed local synthetic 8-second integration tests; Gemini runtime and perceptual listening QA remain unverified. Keep legacy `tools/mix.py` and notebook `audio4.py` as reference/style-specific engines until their paths and inputs are separately verified.

## 6. Visual assets and rendering

- Use Gemini image/video generation tools only when available and appropriate, or use user-uploaded assets. Never attempt internet downloads from the sandbox.
- Keep a manifest of generated/uploaded assets and their scene assignments.
- Reuse the existing runnable style examples rather than rebuilding them from scratch.
- Check the current runtime before choosing an engine. Most recent shared audit snapshot was from a Claude sandbox, **not Gemini**: Python 3.12.3, Pillow 13, NumPy 2.5.4, SciPy 1.18.1, FFmpeg 6.1.1, about 1 CPU core and 4 GB RAM; Skia, Playwright, network asset downloads, paid APIs and WhisperX were not available/used there. An earlier Phase-0 snapshot reported Python 3.11.2 and Node 18.20.4. These are historical environment reports, not proof of the current Gemini runtime. Re-check the actual active runtime before relying on any version, browser, GPU or package.
- Prefer Pillow + NumPy + FFmpeg for code-drawn rendering. Do not depend on Skia or Playwright unless they are subsequently installed with approval and verified.
- For offline Hindi/Hinglish/Mixed cinematic rendering and captions without Skia/Playwright, use `scripts/hindi_font_renderer.py` (RAQM + `fontTools` coverage mandatory), `scripts/cinematic_captions.py`, `scripts/cinematic_render.py` (1080×1920, 30 fps, decoded audio sample verification), and `scripts/audio_pipeline.py` (supports `playful`/`mystery` mood fallbacks). Run `python3 scripts/test_regression_suite.py` to verify.
- Existing notebook `vid4.py` must be adapted before reuse: remove hard-coded `/mnt/user-data/uploads/` assumptions, hard-coded audio glob, fixed voice duration, absolute font paths and any `/home/claude` import path. Resolve project assets relative to the project folder.
- Use `fc-match` / `fc-list` to locate system fonts at runtime. Do not bundle font binaries in the Skill upload.
- For Devanagari captions, run `python3 scripts/test_hindi_render.py`, check Pillow's RAQM support and inspect the generated test frame. The script discovers Noto Sans Devanagari at runtime and does not bundle font files. A successful font lookup or PNG export alone does not prove correct conjunct rendering.
- Use 1080×1920 at 30 fps as the delivery target, but test a short low-resolution segment first; the latest shared non-Gemini audit snapshot was resource-limited (about 1 CPU core / 4 GB RAM). Avoid excessive parallel workers.

## 7. Branding

Use the supplied SparkEdge branding package as the only source of brand identity. The original master logo is immutable: never redraw, recolor, crop into a new design, distort, replace, or generate a substitute. Keep the supplied yellow/orange lightning bolt, red SPARK, cyan EDGE, and dark-background treatment intact. Use the provided wordmark/icon/watermark variants for their intended roles; do not improvise new brand colors.

Brand assets are separate from the video engine and are optional/configurable per project:
- Original master logo and approved wordmark/icon variants.
- Short intro/logo-reveal asset, only when it does not delay the opening hook.
- Channel watermark, subtle and inside the safe area.
- Approved GIF/animation asset where appropriate.
- Outro with the approved logo/name and optional CTA.

Default to no intro if it weakens the first 1–2 seconds. Keep the main narration and visuals full-length; brand elements must never shorten the voiceover. If an animation asset is unavailable or fails, use the exact original static logo. Never use a preview GIF as the final intro unless it has been explicitly approved as the production asset.

## 8. QA and delivery

Before delivery:
- render internal contact sheets and inspect key frames;
- verify scene-to-narration relevance and continuity;
- inspect Hindi conjuncts/matras and Roman Hinglish spelling;
- check safe margins, readable type, no clipped props or faces;
- check original logo integrity and watermark opacity;
- check black/frozen frames, frame rate, resolution and full narration duration;
- check audio peaks/clipping and voice intelligibility;
- verify output file exists and is playable with `ffprobe`.

Deliver when available:
- `final_video.mp4`;
- `captions.srt`;
- `thumbnail.png`;
- `project_report.md` with style, duration, timing confidence, assets, sources/credits and QA results.

Also provide a concise YouTube package: title, description, 5–8 relevant hashtags and a pinned-comment idea. Do not claim a file or test exists unless it was actually created and checked.

## 9. Project hygiene and phase discipline

- Keep original Skill files intact; work in a staging copy and preserve a rollback backup.
- Do not upload `.otf`, `.ttf` or `.mjs` files into the Gemini Skill package.
- Do not run internet-dependent downloaders or package installers in the restricted sandbox.
- Keep source licenses and attribution notices when adapting third-party code. The Cinematic Film source is MIT-licensed; retain its copyright and license notice for any substantial reused code.
- Implement one module at a time. After each change, run its relevant test, inspect output and report pass/fail before continuing.

