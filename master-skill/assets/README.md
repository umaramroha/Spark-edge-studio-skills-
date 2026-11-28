# SparkEdge Studio — Assets Manifest

This directory contains the branding assets used by SparkEdge Studio. Preserve the supplied brand identity and original master files.

## Current approved motion assets

The latest user-approved motion assets are stored in `branding/`:

| File | Intended role | Aspect ratio |
|---|---|---:|
| `branding/Sparkedge logo 1 . 1 video.mp4` | Square logo animation / standalone brand reveal | 1:1 |
| `branding/intro for shorts.mp4` | Optional opening bumper for vertical Shorts | 9:16 |
| `branding/outro for Shorts.mp4` | Optional closing bumper for vertical Shorts | 9:16 |
| `branding/Spark edge GIF.gif` | Square animated logo asset | 1:1 |

The aspect ratios and intended roles above follow the user's supplied descriptions. The current files were subsequently probed with FFprobe; see [branding/README.md](branding/README.md) for measured dimensions, durations, codecs, frame rates and audio streams. These metadata checks do not constitute frame-by-frame visual or sound-quality approval.

See [branding/README.md](branding/README.md) for the approved-asset usage rules.

## Original static brand assets

The supplied branding ZIP was inspected and contained these original PNG assets:

- `logo/SPARKEDGE_MASTER_ORIGINAL.png`
- `logo/SPARKEDGE_MASTER_TRIMMED.png`
- `logo/SPARKEDGE_LIGHTNING_ICON.png`
- `logo/SPARKEDGE_WORDMARK.png`
- `watermark/SPARKEDGE_WATERMARK_420.png`
- `watermark/SPARKEDGE_ICON_WATERMARK_256.png`

All six PNGs were re-extracted from the supplied ZIP and each file's size plus Dropbox block-based content hash matched the existing manifest exactly. Their source integrity is verified. They are **not yet committed into this repository**, so do not assume the `logo/` or `watermark/` paths exist in a GitHub checkout.

## Identity and editing rules

- Preserve original master artwork byte-for-byte; never redraw, recolor, distort, or overwrite supplied masters.
- Use square assets without stretching them to fill a 9:16 canvas; preserve aspect ratio.
- Intro and outro are optional editorial elements. Do not let them weaken the narration hook or interrupt story continuity.
- Do not automatically stack the square logo animation, GIF, intro, and outro in one video.
- Keep branding asset selection configurable and separate from rendering code.
- Narration remains the duration master; branding elements must not truncate narration.

## Superseded and rejected files

- `Gemini_Generated_Gif_npeunnpeunnpeunn.gif` and `video_20261128_000538.mp4` are superseded interim assets. Do not select them when the current approved files are available.
- `SPARKEDGE_ELECTRIC_LOGO_REVEAL_PREVIEW-1.gif` was explicitly rejected by the user. Never use it in production.

**Status:** The four current approved motion assets are committed under `branding/`. The six original static PNG assets have been inspected in the supplied ZIP but must be committed separately before this manifest can mark them as repository files.
