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

Branding is a separate optional pass. If the approved assets are not staged locally, skip it and finish the base render. Never assume a live Dropbox mount. Keep the original logo files immutable.

- Copy only the needed assets into `PROJECT/branding/` without changing their bytes. Verify staged files against the Dropbox content hashes:

```bash
python3 scripts/verify_brand_assets.py --root PROJECT/branding --manifest brand_assets_manifest.example.json
```

- Start with `brand_config.example.json`; copy to the project only after the user-approved assets and animation roles have been verified.
- Watermark/animation overlays must be explicitly configured; animation entries require `approved: true`.
- Keep the preview-named electric reveal GIF disabled unless explicitly approved.
- Run the overlay only after the base render:

```bash
python3 scripts/brand_overlay.py --project PROJECT --input out/final.mp4 --out out/final_video.mp4
```

If branding is disabled, the deliverable remains `out/final.mp4`. If enabled, use `out/final_video.mp4` as the final candidate.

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

The regression suite covers the production Devanagari/mixed caption path, punctuation timing, audio-duration clamping and invalid media-clip ranges. A GitHub Actions pass validates the repository's automated test environment, not the user's current Gemini runtime. The moving-video renderer and branding overlay still require an actual short end-to-end Gemini runtime test. Dropbox-supplied animation binaries require visual inspection before assigning production roles. The active multimodal model chooses scenes from inspected contact sheets; the helper scripts do not provide semantic video understanding. Subject tracking is not implemented.
