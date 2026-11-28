# SparkEdge Studio — Approved Branding Assets

This directory contains the current approved branding motion assets supplied by the user. These four files supersede the earlier draft GIF/video assets for production use.

## Approved assets

| File | Intended role | Aspect ratio |
|---|---|---:|
| `Sparkedge logo 1 . 1 video.mp4` | Square logo animation / standalone brand reveal | 1:1 |
| `intro for shorts.mp4` | Opening bumper for vertical Shorts | 9:16 |
| `outro for Shorts.mp4` | Closing bumper for vertical Shorts | 9:16 |
| `Spark edge GIF.gif` | Square animated logo asset; optional branding use | 1:1 |

Media properties were independently probed with FFprobe from the repository files on 2026-11-29:

| File | Verified media properties |
|---|---|
| `Sparkedge logo 1 . 1 video.mp4` | 1080×1080, H.264, yuv420p, 10.027 s, 302 frames, approx. 30.119 fps, AAC stereo 44.1 kHz |
| `Spark edge GIF.gif` | 720×720, GIF, 3.500 s, 84 frames, 25 fps average, BGRA pixel format (alpha-capable), no audio |
| `intro for shorts.mp4` | 1080×1920, H.264, yuv420p, 5.044 s, 153 frames, approx. 30.334 fps, AAC stereo 44.1 kHz |
| `outro for Shorts.mp4` | 1080×1920, H.264, yuv420p, 10.000 s, 302 frames, approx. 30.200 fps, AAC stereo 44.1 kHz |

These are stream/container metadata checks, not a frame-by-frame visual or sound-quality review.

## Usage rules

- Use the dedicated 9:16 intro and outro only in vertical Shorts projects.
- Treat the 1:1 MP4 and GIF as square logo assets. Do not stretch them to fill a 9:16 frame; preserve aspect ratio and place/scale them intentionally.
- Intro/outro are optional editorial elements, not mandatory on every Short. Avoid harming the narration hook, pacing, or story continuity.
- The 9:16 intro and outro contain AAC audio. The bumper assembler keeps bumper audio silent by default so it cannot unexpectedly compete with narration; include it only with the explicit `--include-bumper-audio` option.
- The square MP4 also contains AAC audio; the existing timed-overlay path treats it as a visual overlay and does not mix that source audio.
- Do not automatically stack the square logo animation, GIF, intro, and outro in one video. Choose only what serves the edit.
- Preserve supplied files as masters. Do not recolor, distort, crop, overwrite, or recompress the originals. Make derived copies only when required by the render pipeline.
- Keep narration as the duration master. Branding bumpers must be accounted for in the final timeline and must not accidentally truncate narration.
- Do not generate preview renders during the branding setup phase; perform actual integration/render validation in the final verification phase.

## Superseded / rejected drafts

The earlier `Gemini_Generated_Gif_npeunnpeunnpeunn.gif` and `video_20261128_000538.mp4` were interim selections and are superseded by the four current assets listed above. Do not select them when the current files are available.

Never use `SPARKEDGE_ELECTRIC_LOGO_REVEAL_PREVIEW-1.gif`; the user explicitly rejected it.
