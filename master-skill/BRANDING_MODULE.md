# SparkEdge Studio — Branding Module

**Status:** implemented as an optional branding layer. The original working Skill and base renderer remain unchanged.

## Why this is separate

The SparkEdge logo was supplied after the original Skill. This module is a separate brand layer and must never be folded into or substituted for `original/SKILL.md`.

## Approved static assets

The six original PNGs are committed in the repository:

| Repository path | Intended role |
|---|---|
| `assets/logo/SPARKEDGE_MASTER_ORIGINAL.png` | Immutable master; source of identity |
| `assets/logo/SPARKEDGE_MASTER_TRIMMED.png` | Compact full-logo variant |
| `assets/logo/SPARKEDGE_WORDMARK.png` | Wordmark-only use |
| `assets/logo/SPARKEDGE_LIGHTNING_ICON.png` | Icon-only use |
| `assets/watermark/SPARKEDGE_WATERMARK_420.png` | Full-logo watermark |
| `assets/watermark/SPARKEDGE_ICON_WATERMARK_256.png` | Small icon watermark |

The six PNGs are tracked by the pinned Dropbox content hashes in `brand_assets_manifest.example.json`. `scripts/verify_brand_assets.py` verifies copied static PNGs against that manifest. It does not approve or verify motion assets.

Do not redraw, recolor, stretch, crop away logo artwork, add the word “STUDIO”, or generate replacement branding. Preserve each supplied PNG byte-for-byte when copying it. Scaling for display must preserve aspect ratio.

## Current approved motion assets

These four user-approved files are committed in `assets/branding/`:

| File | Intended role | Aspect ratio |
|---|---|---:|
| `Sparkedge logo 1 . 1 video.mp4` | Square logo animation / standalone brand reveal | 1:1 |
| `Spark edge GIF.gif` | Square animated logo | 1:1 |
| `intro for shorts.mp4` | Optional opening bumper for vertical Shorts | 9:16 |
| `outro for Shorts.mp4` | Optional closing bumper for vertical Shorts | 9:16 |

FFprobe metadata for all four files is recorded in [assets/branding/README.md](assets/branding/README.md). Metadata probing confirms stream/container properties only; it is not a frame-by-frame visual or sound-quality review. `scripts/verify_brand_media.py` provides repository-level media checks, not creative approval.

## Superseded and rejected files

- `SPARKEDGE_ELECTRIC_LOGO_REVEAL_PREVIEW-1.gif` was explicitly rejected by the user. Never use it.
- `Gemini_Generated_Gif_npeunnpeunnpeunn.gif` and `video_20261128_000538.mp4` were interim selections and are superseded. Do not select them when the four current approved assets are available.

## Project staging

Copy only the required, approved repository assets into the active project's local folder when the Gemini runtime can access the repository files:

```text
PROJECT/
  branding/
    SPARKEDGE_MASTER_ORIGINAL.png
    SPARKEDGE_MASTER_TRIMMED.png
    SPARKEDGE_WORDMARK.png
    SPARKEDGE_LIGHTNING_ICON.png
    SPARKEDGE_WATERMARK_420.png
    SPARKEDGE_ICON_WATERMARK_256.png
    Sparkedge logo 1 . 1 video.mp4
    Spark edge GIF.gif
    intro for shorts.mp4
    outro for Shorts.mp4
  brand_config.json
  out/
    final.mp4
    final_video.mp4
    final_branded.mp4
```

The repository copies are committed, but a Gemini session is not guaranteed to have this repository mounted or to have a live Dropbox connection. If the required asset is not present in the active project workspace, render the unbranded base video and report the missing filename. Never fabricate, redraw or recolor it.

## Configuration and use

Start from `brand_config.example.json`. The safe default is watermark disabled and no animations.

- **Watermark:** choose the full wordmark or icon; keep it subtle, inside Reels safe zones, and away from captions/controls.
- **Square logo animation:** the 1:1 MP4/GIF may be used as an explicitly selected timed visual overlay with `brand_overlay.py`. Preserve its aspect ratio; do not use it as a 9:16 bumper. The overlay path ignores animation audio and retains the base narration audio.
- **Shorts intro/outro:** the dedicated 9:16 MP4s are timeline segments, not overlays. Use `branding_timeline.py` only when the project explicitly selects a bumper. They may be used separately or together; both together add about 15.044 seconds to the output. The base narration is retained in full. Bumper audio is silent by default; use `--include-bumper-audio` only when explicitly selected.
- **Optional means optional:** no intro is preferable to weakening the opening hook. Do not automatically stack the square logo animation, GIF, intro and outro in one video.
- Animation overlay entries must contain `approved: true`; the overlay renderer rejects unapproved entries. The timeline bumper assembler is a separate operation.
- Do not trim, speed up or time-stretch narration to fit branding. Check the final target duration after adding bumpers.

## Render integration

For a watermark or a selected square logo animation overlay, run after the base render:

```bash
python scripts/brand_overlay.py --project PROJECT --input out/final.mp4 --out out/final_video.mp4
```

For explicitly selected 9:16 bumpers, use the separate timeline assembler:

```bash
python scripts/branding_timeline.py \
  --input out/final.mp4 \
  --intro "assets/branding/intro for shorts.mp4" \
  --outro "assets/branding/outro for Shorts.mp4" \
  --out out/final_branded.mp4
```

Omit either `--intro` or `--outro` when it is not selected. The assembler normalizes the timeline to the supported vertical output and keeps the complete main audio. Bumper audio remains silent unless `--include-bumper-audio` is explicitly supplied.

## QA checklist

1. Confirm the staged master PNG matches the approved source; never alter the source.
2. Inspect final frame(s) for intact bolt, SPARK/EDGE lettering, transparent edges and no distortion.
3. Check watermark opacity, placement, caption clearance and Shorts/Reels safe zones.
4. Check an intro does not obscure the opening hook and an outro does not obscure the final spoken line.
5. Probe base and branded outputs; verify playability, dimensions, frame rate, full narration and expected audio streams.
6. If an asset is missing, uncertain or causes FFmpeg failure, omit the branding pass and preserve the base render.
7. Never claim Gemini end-to-end validation from a synthetic GitHub test.

## Current transfer and verification boundary

All six static PNGs and all four current approved motion assets are present in the GitHub repository. Static PNG integrity checks and motion-asset metadata probes are available. Copying the selected files into the active Gemini project workspace, final frame-by-frame visual/sound review, and an actual end-to-end Gemini render remain separate Part 6 verification tasks.
