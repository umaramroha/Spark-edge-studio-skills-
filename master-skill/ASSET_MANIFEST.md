# SparkEdge Studio — Asset Manifest

This manifest records the supplied brand files. The master logo is immutable.

## Approved identity files (Dropbox source: `/sparkedge_branding_v1/`)

- `logo/SPARKEDGE_MASTER_ORIGINAL.png` — master source; preserve byte-for-byte.
- `logo/SPARKEDGE_MASTER_TRIMMED.png` — supplied trimmed variant.
- `logo/SPARKEDGE_WORDMARK.png` — supplied wordmark.
- `logo/SPARKEDGE_LIGHTNING_ICON.png` — supplied icon.
- `watermark/SPARKEDGE_ICON_WATERMARK_256.png` — icon watermark.
- `watermark/SPARKEDGE_WATERMARK_420.png` — wordmark watermark.
- `previews/logo_on_dark.jpg`, `previews/logo_on_light.jpg` — reference previews only; not production logo sources.

## Animation / video files supplied separately

- `SPARKEDGE_ELECTRIC_LOGO_REVEAL_PREVIEW-1.gif` — explicitly named preview; do not silently promote it to final intro.
- `Gemini_Generated_Gif_npeunnpeunnpeunn.gif` — supplied GIF; intended role must be confirmed by inspecting the asset.
- `video_20261128_000538.mp4` — supplied MP4; role (intro, outro, or other clip) is not yet verified.

## Integration rule

Keep source files unchanged. Copy approved binary assets into the final package only after their exact role and integrity are verified. The video-generation Skill must fall back to the original static master logo if an animation is unavailable. Never substitute a newly generated or recolored logo.
