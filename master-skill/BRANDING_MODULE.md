# SparkEdge Studio — Branding Module

**Status:** integrated as an optional post-render module. The original working Skill and base renderer remain unchanged.

## Why this is separate

The SparkEdge logo was created after the original Skill. This module is a later brand layer. It must never be folded into or substituted for `original/SKILL.md`.

## Source-of-truth assets

Keep the Dropbox package as the immutable source until a verified binary copy exists in the project:

| Source asset | Intended role |
|---|---|
| `logo/SPARKEDGE_MASTER_ORIGINAL.png` | Immutable master; source of identity |
| `logo/SPARKEDGE_MASTER_TRIMMED.png` | General-purpose compact full logo |
| `logo/SPARKEDGE_WORDMARK.png` | Wordmark-only use |
| `logo/SPARKEDGE_LIGHTNING_ICON.png` | Icon-only use |
| `watermark/SPARKEDGE_WATERMARK_420.png` | Full-logo video watermark |
| `watermark/SPARKEDGE_ICON_WATERMARK_256.png` | Small icon watermark |
| `previews/logo_on_dark.jpg`, `previews/logo_on_light.jpg` | Preview/reference only |

Do not redraw, recolor, stretch, crop away logo artwork, add the word “STUDIO”, or generate replacement branding. Preserve each supplied PNG byte-for-byte when copying it. Scaling for display must preserve aspect ratio.

## Animation approval gate

The Dropbox GIF/MP4 files are separate from the static logo folder. Their actual visual content and intended role must be inspected before use.

- `SPARKEDGE_ELECTRIC_LOGO_REVEAL_PREVIEW-1.gif`: preview-labelled; disabled by default. Never promote it silently.
- `Gemini_Generated_Gif_npeunnpeunnpeunn.gif`: unclassified until visually inspected.
- `video_20261128_000538.mp4`: unclassified until visually inspected.

An animation can be enabled only after it is visually checked, confirmed to preserve the approved logo artwork, assigned a role (intro/outro), and explicitly approved in the project config. Do not infer approval from its presence in Dropbox.

## Project layout

Copy only verified assets into a project's local folder when the active runtime can access them:

```text
PROJECT/
  branding/
    SPARKEDGE_MASTER_ORIGINAL.png
    SPARKEDGE_MASTER_TRIMMED.png
    SPARKEDGE_WORDMARK.png
    SPARKEDGE_LIGHTNING_ICON.png
    SPARKEDGE_WATERMARK_420.png
    SPARKEDGE_ICON_WATERMARK_256.png
    approved_intro.gif       # optional; only after inspection/approval
    approved_outro.mp4       # optional; only after inspection/approval
  brand_config.json
  out/
    final.mp4
    final_video.mp4
```

Never assume Gemini can read the connected Dropbox directly. If assets are absent, render the unbranded base video and report the missing filenames. Do not fabricate or redraw them.

## Configuration

Start from `brand_config.example.json`. The safe default is watermark disabled and no animations. Enable the watermark only after its PNG is staged. Add an animation only after inspection and approval.

- Watermark: choose full wordmark or icon; keep it subtle, inside Reels safe zones, and away from captions/controls.
- Intro: use only if it does not weaken the first 1–2 second hook. Prefer no intro over a slow reveal.
- Outro: use only inside the existing narration/video duration. Do not append a duration-extending segment.
- Every animation entry must contain `approved: true`; the renderer rejects unapproved entries.
- Time ranges are seconds on the already-rendered base video. They do not extend its duration.
- Supported positions: `top-left`, `top-right`, `bottom-left`, `bottom-right`, `center`.

## Render integration

Render the normal SparkEdge video first. Then, if the project config enables branding and all referenced assets exist, run:

```bash
python scripts/brand_overlay.py --project PROJECT --input out/final.mp4 --out out/final_video.mp4
```

The module uses FFmpeg to composite transparent PNG/GIF/MP4 overlays. Animation audio is ignored; the base video's narration audio stream is copied. The module verifies output duration, resolution and audio codec before replacing the requested output path. If branding is disabled or no config exists, keep the base video as the deliverable. If an animation is unavailable but the verified static master logo is staged, use the static logo; if no approved logo binary is staged, skip branding and report the missing asset.

## QA checklist

1. Confirm the staged master PNG matches the approved Dropbox source; never alter the source.
2. Inspect the final frame(s) for intact bolt, SPARK/EDGE lettering, transparent edges and no distortion.
3. Check watermark opacity, corner placement, caption clearance and Shorts/Reels safe zones.
4. Check intro does not obscure the hook and outro does not obscure the final spoken line.
5. Probe base and branded outputs; duration, dimensions and audio codec must match.
6. If any asset is missing, unapproved, visually uncertain or causes FFmpeg failure, omit the branding overlay and preserve the base render.
7. Never claim Gemini end-to-end validation from a synthetic GitHub test.

## Current transfer/verification boundary

The six static PNGs and three separate animation/video candidates have been inventoried in Dropbox. Their binary contents are not yet staged in this GitHub repository/runtime. The branding overlay code has synthetic regression coverage, but actual supplied-brand visual inspection and Gemini runtime verification remain separate required checks.
