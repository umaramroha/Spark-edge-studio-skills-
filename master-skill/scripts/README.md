# SparkEdge Studio — Preserved Workflow Scripts

These scripts are copied from the existing user-supplied SparkEdge Studio Dropbox project. They are retained as supporting modules for the Master Skill; the rendering workflow has not been replaced.

## Included modules

| Script | Role |
|---|---|
| `audio_cue_director.py` | Creates restrained scene-level SFX cue plans from an approved scene plan |
| `audio_engine.py` | Generates procedural SFX and mixes narration, effects and optional music |
| `audio_pauses.py` | Offline pause detection support |
| `music_bed.py` | Generates an original procedural background music bed |
| `hindi_font_renderer.py` | Hindi/Devanagari font discovery and rendering support |
| `test_hindi_render.py` | Hindi glyph-shaping diagnostic render test |
| `test_regression_suite.py` | Regression checks for the cinematic/Hindi workflow |
| `cinematic_captions.py` | Cinematic caption layout/rendering support |
| `cinematic_render.py` | Offline cinematic video rendering support |
| `audio_pipeline.py` | Audio pipeline helper and mood fallbacks |
| `word_timing.py` | Word/phrase timing helper |
| `hindi_timing.py` | Hindi/Hinglish timing estimation helper; estimates are not verified forced alignment |
| `check_script.py` | Script validation helper |
| `render_reel.py` | Reel rendering entry/helper |
| `qa_frames.py` | Frame QA helper |

## Important operating notes

- These files were copied from the supplied Dropbox project; source copies remain separate.
- Do not assume every script is a standalone command. Follow the Master Skill and inspect each script's CLI/help and imports before running it.
- Check the current Gemini runtime and installed dependencies before selecting an engine.
- Do not install packages or download assets without user approval.
- Do not claim a test passed unless it was actually executed in the target runtime.
- For Devanagari output, run `python3 scripts/test_hindi_render.py` and visually inspect its diagnostic frame before a full render.
- Keep the original narration duration intact; timing estimates must not be described as exact word alignment.
