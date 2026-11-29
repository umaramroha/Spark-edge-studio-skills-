# SparkEdge Studio — Production Workflow Runbook

This runbook connects the existing SparkEdge modules into one repeatable production sequence. It is a workflow guide, not a replacement renderer. Keep `original/SKILL.md` unchanged.

## 1. Project layout

Create one project folder per video:

```text
PROJECT/
  audio/
    narration.wav
    timing.json              # use this OR data/lines.json
    sfx_cues.json            # optional
    music.wav                # optional; only with approval
  data/
    lines.json               # use this OR audio/timing.json
    words.json               # optional trusted word timings
  media_inbox/               # user/Gemini supplied MP4, GIF and stills
  media_intake/              # generated inventory, samples and contact sheet
  media_clips.json           # optional selected moving footage
  scene_plan.json            # optional scene/visual plan
  branding/                  # optional verified, approved assets
  brand_config.json          # optional; copy/edit the example only after approval
  out/
```

Keep original media read-only. Work from project copies where conversion is needed.

## 2. Runtime preflight

Before rendering, verify the active Gemini environment rather than relying on historical machine snapshots:

```bash
python3 --version
ffmpeg -version
ffprobe -version
python3 -c "import PIL, numpy, scipy, fontTools; from PIL import features; print('Pillow', PIL.__version__, 'RAQM', features.check_feature('raqm'), 'NumPy', numpy.__version__, 'SciPy', scipy.__version__, 'fontTools', fontTools.__version__)"
fc-match "Noto Sans Devanagari"
```

The production caption path uses Noto Sans Devanagari with Pillow RAQM for Hindi and mixed Hindi/English, plus Noto Sans for Latin runs. RAQM and a matching Devanagari font are mandatory for Devanagari output; Latin-only output can continue without them. The regression suite exercises the actual main caption renderer. Do not install packages or download files without approval; if a required Hindi dependency is absent, stop the Devanagari render and report the blocker.

## 3. Intake and scene planning

1. Put the complete voiceover at `audio/narration.wav`. Preserve the original.
2. Put supplied images/clips in `media_inbox/`.
3. Inventory media:

```bash
python3 scripts/media_intake.py --project PROJECT --input media_inbox --sample-count 8
```

4. Inspect `media_intake/media_inventory.json` and `contact_sheet.jpg` with the available multimodal vision capability. Select only relevant, decodable moments. This semantic selection is done by the active model, not by the Python intake script.
5. For Hindi/Hinglish scripts, put the approved narration lines in `script.json` and generate pause-anchored estimated timings:

```bash
python3 scripts/hindi_timing.py PROJECT --audio audio/narration.wav
# Optional: lock the line-boundary times (seconds from audio start)
python3 scripts/hindi_timing.py PROJECT --audio audio/narration.wav --cuts "2.4,5.8,9.1"
```

   Supply one timestamp per line boundary (or include the first line start as the first value). Manual cuts must be finite, increasing and inside detected speech. Automatic pause anchors stay between locked cuts. Word-level times remain estimates, not forced alignment. The script writes `data/lines.json`, `data/words.json` and `data/words.txt`. Then build `scene_plan.json` for the selected renderer. Keep caption/scene timing within measured narration duration.
6. If moving footage is selected, write `media_clips.json` using narration-timeline `start`/`end`, source `source_start`, and inspected static focal coordinates. Split a clip into segments when its subject moves substantially. Continuous subject tracking is not implemented.

## 4. Audio policy — narration remains master

- **Default: narration + relevant SFX; music OFF.** Every narration-led video runs `audio_pipeline.py`. It reads the scene plan and generates restrained SFX cues for visible actions (such as a page turn, object placement, footsteps, door movement or transition). Do not add sounds merely to fill silence.
- The pipeline always creates `audio/mix.wav` with full narration plus any relevant SFX, without generating music unless the user selects a music mood. Render this approved mix using `--audio audio/mix.wav`; a stale mix is never selected automatically over source narration.
- Scene plans may include `sfx` events per scene. Each event uses `type`, optional `at` (seconds relative to scene start), `dur`, `gain` and `pan`. Supported Foley approximations include `paper`, `page_turn`, `object_place`, `soft_place`, `footstep`, and `door_creak`; cinematic accents include `whoosh`, `impact`, `heartbeat`, `tick`, `riser`, `pulse`, `shimmer`, and `pop`. Times are validated against the scene and narration duration.
- These built-in Foley effects are procedural approximations, not real field recordings. When a highly authentic object sound is essential, use a user-provided or properly licensed recording.
- **Music is a separate opt-in choice.** Available moods: `documentary` (neutral cinematic), `tension` (mystery/suspense), `calm` (soft/emotional), and `inspiring` (hopeful/energetic). Only after the user selects a mood, run `audio_pipeline.py --music --mood <selected-mood>` or mix a user-owned/licensed track. Never enable music by default.
- Never trim, speed up or time-stretch narration to fit footage, SFX, music or a brand overlay.

## 5. Render with the existing SparkEdge renderer

The main renderer now shapes Devanagari and mixed Hindi/English through RAQM. Run the diagnostic as an environment/visual check (the automated regression suite also exercises the main caption pipeline):

```bash
python3 scripts/test_hindi_render.py
```

Then render:

```bash
python3 scripts/cinematic_render.py --project PROJECT --audio audio/narration.wav --out out/final.mp4 --srt out/captions.srt --size 1080x1920 --fps 30
```

If an approved SFX/music mix was created, replace `audio/narration.wav` with `audio/mix.wav`. The renderer accepts an optional `media_clips.json`; supplied clip audio is ignored and the selected audio track remains the sole audio master. The implementation supports per-segment static focal points, not continuous tracking.

## 6. Optional branding

Branding is a separate optional pass. The current approved motion assets are committed in `master-skill/assets/branding/`; copy only the selected file(s) into `PROJECT/branding/` when needed. Never assume a live Dropbox mount. Preserve all supplied masters unchanged.

### Current approved motion assets

- `Sparkedge logo 1 . 1 video.mp4` — square 1:1 logo animation.
- `Spark edge GIF.gif` — square 1:1 animated logo.
- `intro for shorts.mp4` — 9:16 Shorts intro bumper.
- `outro for Shorts.mp4` — 9:16 Shorts outro bumper.

The four motion assets are committed and their dimensions, duration, frame rate, codecs and audio streams have been probed from the repository files. See `assets/branding/README.md` for the verified metadata. These metadata checks do not replace visual or sound-quality review of the finished edit. Do not stretch square assets to 9:16.

### Static PNG assets

All six original PNG assets are committed in the repository under `assets/logo/` and `assets/watermark/`. The manifest lists these six files and their expected identities. When copying them into `PROJECT/branding/`, verify their byte identity with:

```bash
python3 scripts/verify_brand_assets.py --root PROJECT/branding --manifest brand_assets_manifest.example.json
```

This manifest covers only the six static PNG originals. It does not describe or verify the four approved motion assets.

### Integration rules and current renderer boundary

- Start with `brand_config.example.json`; keep branding disabled unless the project explicitly selects an approved asset.
- `brand_overlay.py` supports watermark images and time-windowed animation overlays; it does **not** assemble opening or closing bumpers.
- The separate `branding_timeline.py` script assembles explicitly selected 9:16 intro/outro MP4s as timeline segments. Do not pass these bumpers to `brand_overlay.py` as a substitute for timeline concatenation.
- The square GIF/MP4 may be used as a time-windowed overlay only when explicitly selected and after its actual media properties are probed. The current square MP4 is 10.027 seconds and includes AAC audio; the overlay path is visual-only and does not mix that audio. The GIF is 3.5 seconds, 720×720, and has an alpha-capable BGRA pixel format.

### Optional 9:16 intro/outro timeline assembly

The approved Shorts intro is 5.044 seconds and the outro is 10.000 seconds; both are 1080×1920 H.264 MP4s with AAC stereo audio. They are timeline segments, not overlays. After rendering the narration-led base video, assemble only the bumper(s) explicitly selected for that project:

```bash
python3 scripts/branding_timeline.py \
  --input out/final.mp4 \
  --intro "assets/branding/intro for shorts.mp4" \
  --outro "assets/branding/outro for Shorts.mp4" \
  --out out/final_branded.mp4
```

Bumper audio is silent by default; add `--include-bumper-audio` only when the project's edit explicitly calls for the supplied bumper sound. The base reel's narration/audio is retained in full. The output duration grows by the selected bumper durations (both together add about 15.044 seconds), so check the target Shorts length and hook/pacing before selecting both. The assembler normalizes to 1080×1920, 30 fps, H.264/AAC and rejects square assets as Shorts bumpers. It does not render or alter the original source files.

The bumper assembler is covered by synthetic integration tests for intro/main/outro order, main-audio retention and rejection of square bumpers. Actual user-media metadata is checked by `scripts/verify_brand_media.py`; neither check substitutes for visual and sound review of a final rendered Short.
- Watermark/animation overlays must be explicitly configured; animation entries require `approved: true`.
- Never use `SPARKEDGE_ELECTRIC_LOGO_REVEAL_PREVIEW-1.gif`; the user explicitly rejected it. The earlier `Gemini_Generated_Gif_npeunnpeunnpeunn.gif` and `video_20261128_000538.mp4` are superseded.
- Run the supported overlay only after the base render:

```bash
python3 scripts/brand_overlay.py --project PROJECT --input out/final.mp4 --out out/final_video.mp4
```

If branding is disabled, the deliverable remains `out/final.mp4`. If a supported overlay is enabled, use `out/final_video.mp4` as the overlay candidate. If intro/outro bumpers are selected, use the separately assembled `out/final_branded.mp4` as the bumper candidate; combine overlay and bumper passes only when the intended timeline is explicitly planned and verified.

## 7. QA and delivery gate

1. Create a contact sheet from representative timestamps with `scripts/qa_frames.py`; inspect it internally. Never require the user to review previews unless requested.
2. Verify the selected clips match narration, all media ranges stay within source and narration duration, and no subject is unintentionally cropped.
3. Check Devanagari shaping, caption spelling, safe margins, black/frozen frames, continuity and logo integrity.
4. Use `ffprobe` to confirm MP4 playability, H.264/AAC, resolution, frame rate, full narration duration and audio stream. For a branded output, verify duration/audio preservation against the base render.
5. Check audio peaks/clipping and voice intelligibility. Confirm source narration was not shortened.
6. Deliver only files that actually exist and were verified: MP4, SRT, thumbnail and project report/asset credits where generated. Include YouTube title/description/hashtags/pinned-comment copy when requested or useful.

## 8. Tests and honest limits

Run the complete synthetic regression suite after code changes:

```bash
python3 scripts/test_regression_suite.py
```

The regression suite covers the production Devanagari/mixed caption path, punctuation timing, audio-duration clamping and invalid media-clip ranges. A GitHub Actions pass validates the repository's automated test environment, not the user's current Gemini runtime. The moving-video renderer and branding overlay still require an actual short end-to-end Gemini runtime test. The four approved motion assets have passed repository-level media-property probing and the bumper assembler has synthetic integration coverage. Final visual/sound review and an actual end-to-end render using the user's chosen assets remain part of final verification. The active multimodal model chooses scenes from inspected contact sheets; the helper scripts do not provide semantic video understanding. Subject tracking is not implemented.
