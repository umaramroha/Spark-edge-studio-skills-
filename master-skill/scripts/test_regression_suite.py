#!/usr/bin/env python3
"""SparkEdge renderer integration, regression and negative-test suite."""
from __future__ import annotations

import json
import py_compile
import shutil
import subprocess
import sys
import tempfile
import tracemalloc
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image, ImageDraw
from scipy.io import wavfile

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import check_script
import cinematic_captions
import cinematic_render
import brand_overlay
import audio_engine
import hindi_font_renderer
import music_bed
import word_timing
import verify_brand_assets

TEST_CASES = {
    "Test A": "Tera mood kharab nahi hai. Tere sharir ke andar ek chhota system kaam kar raha hai.",
    "Test B": "Aaj hum jaanenge ki sleep paralysis kya hota hai? Kya ismein insaan hil nahi sakta!",
    "Test C": "Your body needs rest, water, and proper nutrition.",
    "Test D": "Tera mood kharab nahi hai, aur ye baat samajhna zaroori hai.",
}


def make_synthetic_narration(path: Path, duration: float = 6.0, sr: int = 24000) -> Path:
    t = np.linspace(0, duration, int(sr * duration), endpoint=False)
    env = np.zeros_like(t)
    mid = duration / 2.0
    env[(t >= 0.20) & (t < mid - 0.22)] = 0.62
    env[(t >= mid + 0.23) & (t < duration - 0.20)] = 0.62
    sig = env * (0.5 * np.sin(2 * np.pi * 175 * t) + 0.28 * np.sin(2 * np.pi * 350 * t))
    path.parent.mkdir(parents=True, exist_ok=True)
    wavfile.write(path, sr, (sig * 32767).astype(np.int16))
    return path


def run_all(work_dir: Path) -> dict:
    results = []
    work_dir.mkdir(parents=True, exist_ok=True)

    # 1. Syntax check
    py_files = [
        "hindi_font_renderer.py",
        "cinematic_captions.py",
        "hindi_timing.py",
        "word_timing.py",
        "check_script.py",
        "cinematic_render.py",
        "music_bed.py",
        "audio_pipeline.py",
        "media_intake.py",
        "brand_overlay.py",
    ]
    for fn in py_files:
        py_compile.compile(str(SCRIPTS_DIR / fn), doraise=True)
    results.append({"id": "REG-01", "name": "Syntax py_compile (production scripts)", "status": "PASS", "detail": f"Compiled {len(py_files)} files"})

    # 2. check_script.py on Tests A, B, C, D + non-ASCII/emoji rejection
    for label, text in TEST_CASES.items():
        errs = check_script.validate_script({"lines": [{"text": text}]})
        assert not errs, f"{label} failed: {errs}"
    dev_errs = check_script.validate_script({"lines": [{"text": "à€€à¥à€°à€Ÿ mood kharab nahi hai."}]})
    emo_errs = check_script.validate_script({"lines": [{"text": "Tera mood accha hai ð"}]})
    assert dev_errs and emo_errs, "Devanagari and emoji must be rejected in Roman Hinglish ONLY mode"
    results.append({
        "id": "REG-02",
        "name": "check_script.py (Tests A-D + non-ASCII/emoji rejection)",
        "status": "PASS",
        "detail": {"devanagari_rejected": dev_errs[0], "emoji_rejected": emo_errs[0]},
    })

    # 3. LatinFontRenderer image test on Tests A-D + numbers/punctuation
    renderer = hindi_font_renderer.LatinFontRenderer()
    img = Image.new("RGBA", (1080, 920), (14, 18, 26, 255))
    draw = ImageDraw.Draw(img)
    y = 65
    for lbl, txt in list(TEST_CASES.items()) + [("Punct+Num", "1080p, 30 FPS; 100% ready: yes? no!")]:
        renderer.draw_text(draw, (50, y), f"{lbl}:", 24, fill=(246, 206, 46, 255), bold=True)
        y += 40
        wrapped = renderer.wrap_text(draw, txt, 980, 32, bold=False)
        for ln in wrapped:
            renderer.draw_text(draw, (50, y), ln, 32, fill=(255, 255, 255, 255), bold=False)
            y += 46
        y += 28
    glyph_png = work_dir / "regression_roman_hinglish.png"
    img.save(glyph_png)
    results.append({"id": "REG-03", "name": "LatinFontRenderer (Tests A-D + wrapping + punctuation)", "status": "PASS", "detail": str(glyph_png)})

    # 4. Main caption pipeline: Devanagari and mixed Hindi/English must shape via RAQM.
    dual = hindi_font_renderer.DualFontRenderer()
    # A caller-supplied Latin FontPair must be preserved by the mixed renderer.
    injected_pair = hindi_font_renderer.FontPair(
        dual.latin.fonts.latin_regular, dual.latin.fonts.latin_bold
    )
    injected_dual = hindi_font_renderer.DualFontRenderer(fonts=injected_pair)
    assert injected_dual.latin.fonts is injected_pair, "DualFontRenderer ignored its injected FontPair"
    assert dual.raqm_available, "Pillow RAQM is required for Devanagari shaping"
    assert dual.dev_regular, "Noto Sans Devanagari must be installed for the integration test"
    dev_img = Image.new("RGBA", (900, 420), (12, 16, 22, 255))
    dev_draw = ImageDraw.Draw(dev_img)
    hindi_text = "क्षेत्र दृष्टि प्रज्ञा स्वास्थ्य श्रद्धा"
    mixed_text = "Sleep paralysis में शरीर हिल नहीं पाता।"
    missing_hindi = hindi_font_renderer.check_font_coverage(dual.dev_regular, hindi_text)
    assert not missing_hindi, f"Devanagari font lacks required glyphs: {missing_hindi!r}"
    measured_hindi, _, _ = dual.measure_text(dev_draw, hindi_text, 46, bold=True)
    assert measured_hindi > 0, "Hindi text measured as zero width"
    drawn_hindi = dual.draw_text(dev_draw, (40, 100), hindi_text, 46, fill=(255, 255, 255, 255), bold=True)
    assert drawn_hindi > 0, "Hindi draw call produced no width"
    dual.draw_text(dev_draw, (40, 190), mixed_text, 40, fill=(246, 206, 46, 255), bold=False)
    hindi_chunks = [{"words": [("नींद", 0.0), ("में", 0.35), ("Sleep", 0.7)], "t0": 0.0, "t1": 2.0}]
    caption_engine = cinematic_captions.CinematicCaptions("clean", 720, 1280, hindi_chunks, renderer=dual)
    hindi_layer = caption_engine.render_layer(0.8)
    assert hindi_layer is not None and hindi_layer.getbbox(), "Main caption pipeline produced no Hindi layer"
    layer_pixels = np.asarray(hindi_layer)
    bright_text_pixels = np.count_nonzero(
        (layer_pixels[:, :, 0] > 220) & (layer_pixels[:, :, 1] > 220) &
        (layer_pixels[:, :, 2] > 220) & (layer_pixels[:, :, 3] > 100)
    )
    assert bright_text_pixels > 10, f"Caption layer has no visible glyph pixels: {bright_text_pixels}"
    dev_img.alpha_composite(hindi_layer.resize(dev_img.size))
    hindi_png = work_dir / "regression_devanagari_mixed.png"
    dev_img.save(hindi_png)
    results.append({"id": "REG-05", "name": "Main caption pipeline Devanagari + mixed Hindi/English via RAQM", "status": "PASS", "detail": str(hindi_png)})
    import hindi_timing
    assert hindi_timing.norm("क्षेत्र।") == "क्षेत्र"
    assert hindi_timing.word_weight("क्षेत्र।") > hindi_timing.word_weight("क्षेत्र")
    assert hindi_timing.word_weight("हेलो,") > hindi_timing.word_weight("हेलो")
    assert hindi_timing.parse_cut_times("1.0,2.0", [2, 5], 0.4, 3.0) == {2: 1.0, 5: 2.0}
    assert hindi_timing.parse_cut_times("0.4,1.0,2.0", [2, 5], 0.4, 3.0) == {2: 1.0, 5: 2.0}
    chosen_pause = hindi_timing.choose_pause_anchor(
        [(3.5, 0.4), (2.7, 0.1)], 3.0, 0.5, 3.2, 0.0, 4.0, False
    )
    assert chosen_pause == 2.7 and chosen_pause < 3.2, "Automatic pause crossed a later locked cut"
    for bad_cuts in ("nan,2.0", "2.0,1.0", "-1,2.0", "1.0", "1.0,,2.0"):
        try:
            hindi_timing.parse_cut_times(bad_cuts, [2, 5], 0.4, 3.0)
            raise AssertionError(f"Invalid --cuts accepted: {bad_cuts}")
        except ValueError:
            pass
    results.append({"id": "REG-06", "name": "Production Hindi timing preserves Devanagari tokens, danda punctuation and validates manual cut anchors", "status": "PASS"})
    hindi_project = work_dir / "production_hindi_timing"
    (hindi_project / "audio").mkdir(parents=True, exist_ok=True)
    (hindi_project / "script.json").write_text(json.dumps({
        "lines": [{"text": "नींद में शरीर हिल नहीं पाता।"}, {"text": "क्या यह डरावना अनुभव है?"}]
    }, ensure_ascii=False), encoding="utf-8")
    make_synthetic_narration(hindi_project / "audio/narration.wav", duration=2.5)
    subprocess.run([
        sys.executable, str(SCRIPTS_DIR / "hindi_timing.py"),
        str(hindi_project), "--audio", str(hindi_project / "audio/narration.wav"),
    ], check=True)
    timed_words = json.loads((hindi_project / "data/words.json").read_text(encoding="utf-8"))
    timed_text = [word["w"] for word in timed_words]
    assert "नींद" in timed_text and "पाता।" in timed_text and "अनुभव" in timed_text
    timed_lines = json.loads((hindi_project / "data/lines.json").read_text(encoding="utf-8"))
    assert abs(float(timed_lines["duration"]) - 2.5) < 0.05
    hindi_render_result = cinematic_render.render_project(
        hindi_project, hindi_project / "audio/narration.wav", hindi_project / "out/hindi.mp4",
        width=360, height=640, fps=15, srt_out=hindi_project / "out/hindi.srt",
    )
    assert hindi_render_result["status"] == "ok" and hindi_render_result["video_codec"] == "h264"
    results.append({"id": "REG-06B", "name": "Production Devanagari timing CLI + complete Hindi MP4 render", "status": "PASS", "detail": hindi_render_result})

    # Renderer defaults to source narration, not a stale/unapproved mix.
    audio_select_project = work_dir / "audio_input_selection"
    narration_choice = make_synthetic_narration(audio_select_project / "audio/narration.wav", duration=1.5)
    mix_choice = make_synthetic_narration(audio_select_project / "audio/mix.wav", duration=1.5)
    assert cinematic_render.select_audio_input(audio_select_project) == narration_choice
    assert cinematic_render.select_audio_input(audio_select_project, "audio/mix.wav") == mix_choice
    narration_choice.unlink()
    assert cinematic_render.select_audio_input(audio_select_project) == mix_choice
    results.append({"id": "REG-AUDIO-INPUT", "name": "Renderer prefers narration by default and accepts an explicit approved mix", "status": "PASS"})

    # 5. Narration duration remains the hard upper bound for SFX metadata and tails.
    assert audio_engine.narration_master_duration(6.0, 12.0) == 6.0
    for invalid_duration in (float("nan"), float("inf"), -1.0):
        try:
            audio_engine.narration_master_duration(6.0, invalid_duration)
            raise AssertionError("Invalid declared duration must be rejected")
        except ValueError:
            pass
    audio_dir = work_dir / "audio_duration_clamp"
    make_synthetic_narration(audio_dir / "audio/narration.wav", duration=2.0)
    (audio_dir / "audio/sfx_cues.json").write_text(json.dumps({
        "duration": 8.0,
        "cues": [{"t": 1.8, "dur": 3.0, "type": "whoosh", "gain": 0.3}],
    }), encoding="utf-8")
    # A stale music.wav must not be mixed unless the caller explicitly opts in.
    stale_music = music_bed.generate(2.0, "calm", seed=7, bpm=84)
    wavfile.write(audio_dir / "audio/music.wav", 48000, np.int16(stale_music * 32767))
    mix_run = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "audio_engine.py"), "--project", str(audio_dir)],
        check=True, capture_output=True, text=True,
    )
    mix_report = json.loads(mix_run.stdout)
    assert mix_report["music_used"] is False, "Audio engine silently picked up a stale music.wav"
    mixed_duration = audio_engine.probe_duration(audio_dir / "audio/mix.wav")
    assert abs(mixed_duration - 2.0) < 0.05, f"SFX metadata extended mix beyond narration: {mixed_duration}"
    music_run = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "audio_engine.py"), "--project", str(audio_dir), "--music", "audio/music.wav"],
        check=True, capture_output=True, text=True, cwd=audio_dir,
    )
    assert json.loads(music_run.stdout)["music_used"] is True, "Explicit music opt-in was ignored"
    results.append({"id": "REG-07", "name": "Narration duration clamp + stale music is ignored unless explicitly approved", "status": "PASS", "detail": {"narration_s": 2.0, "mix_s": mixed_duration, "explicit_music_opt_in": True}})
    try:
        audio_engine.make_sfx_track([{"t": 0.2, "type": "whoosh", "gain": float("nan")}], 2.0, audio_dir / "audio/invalid_sfx.wav")
        raise AssertionError("Non-finite SFX gain must be rejected")
    except ValueError as exc:
        assert "non-finite" in str(exc).lower()

    # 6. Font negative tests
    with mock.patch.object(hindi_font_renderer, "fc_match_font", return_value=None):
        try:
            hindi_font_renderer.FontPair.discover()
            raise AssertionError("Expected RuntimeError when Latin font unavailable")
        except RuntimeError as exc:
            font_err = str(exc)
    try:
        renderer.verify_text_coverage("Tera mood ð")
        raise AssertionError("Expected ValueError when glyph is missing")
    except ValueError as exc:
        glyph_err = str(exc)
    results.append({
        "id": "NEG-01..02",
        "name": "Font negative tests (Latin font missing, glyph missing)",
        "status": "PASS",
        "detail": {"font": font_err, "glyph": glyph_err},
    })

    # 5. hindi_timing.py + word_timing.py on Tests A, B, C, D
    t_dir = work_dir / "timing_abcd"
    wav_p = make_synthetic_narration(t_dir / "voice.wav", duration=8.0)
    (t_dir / "script.json").write_text(
        json.dumps({"lines": [{"text": v} for v in TEST_CASES.values()]}, indent=2),
        encoding="utf-8",
    )
    subprocess.run([sys.executable, str(SCRIPTS_DIR / "hindi_timing.py"), str(t_dir), "--audio", str(wav_p)], check=True)
    ldata = json.loads((t_dir / "data/lines.json").read_text(encoding="utf-8"))
    wdata = json.loads((t_dir / "data/words.json").read_text(encoding="utf-8"))
    expected_words = sum(len(v.split()) for v in TEST_CASES.values())  # 16 + 15 + 8 + 11 = 50
    assert ldata["is_exact_alignment"] is False
    assert ldata["duration"] == 8.0
    assert len(wdata) == expected_words, f"Expected {expected_words} words, got {len(wdata)}"
    starts = [w["s"] for w in wdata]
    assert starts == sorted(starts) and all(0.0 <= s <= 8.0 for s in starts)

    wt = word_timing.run(
        {"boundaries": [0.0, 4.0, 8.0], "captions": [TEST_CASES["Test B"], TEST_CASES["Test C"]]},
        [[2.0, 0.3], [5.8, 0.25]],
    )
    assert all(0.0 <= t <= 4.0 for t in wt[0]) and wt[0] == sorted(wt[0])
    assert all(4.0 <= t <= 8.0 for t in wt[1]) and wt[1] == sorted(wt[1])
    try:
        word_timing.run({"boundaries": [0.0, 4.0, 2.0], "captions": ["a", "b"]}, [])
        raise AssertionError("Expected ValueError for invalid boundaries")
    except ValueError as exc:
        inv_timing_err = str(exc)
    results.append({
        "id": "REG-04+NEG-03",
        "name": "hindi_timing & word_timing (Tests A-D, 50 words, monotonic, invalid timing)",
        "status": "PASS",
        "detail": f"{expected_words} words tokenized, monotonic, invalid timing raised: {inv_timing_err}",
    })

    # 6. cinematic_captions.py (_END_PUNCT == ',.?!;:' + SRT clamping)
    assert cinematic_captions._END_PUNCT == set(",.?!;:।॥؟")
    srt_p = work_dir / "clamp_test.srt"
    chunks = [
        {"words": [("Tera", 0.2), ("mood?", 0.8)], "t0": 0.2, "t1": 2.0},
        {"words": [("Wait,", 4.5)], "t0": 4.5, "t1": 8.0},
        {"words": [("beyond", 6.5)], "t0": 6.5, "t1": 7.5},
    ]
    cinematic_captions.write_srt(chunks, total_duration=5.0, out_path=srt_p)
    srt_txt = srt_p.read_text(encoding="utf-8")
    assert "beyond" not in srt_txt and "00:00:05,000" in srt_txt
    results.append({"id": "REG-08", "name": "cinematic_captions (English/Hindi sentence stops + SRT clamping)", "status": "PASS", "detail": "Clamped at 5.0s, dropped cue past duration"})

    # 7. music_bed.py mood fallbacks
    assert music_bed.resolve_mood("playful") == "inspiring"
    assert music_bed.resolve_mood("mystery") == "tension"
    results.append({"id": "REG-09", "name": "music_bed playful/mystery mood fallbacks", "status": "PASS", "detail": "playful->inspiring, mystery->tension"})

    # 8. Negative tests for cinematic_render.py
    neg_dir = work_dir / "neg_render"
    neg_dir.mkdir(parents=True, exist_ok=True)
    empty_wav = neg_dir / "empty.wav"
    wavfile.write(empty_wav, 24000, np.zeros(0, dtype=np.int16))
    try:
        cinematic_render.probe_decoded_audio(empty_wav)
        raise AssertionError("Expected ValueError for empty narration")
    except ValueError as exc:
        empty_err = str(exc)

    shutil.copy(wav_p, neg_dir / "voice.wav")
    (neg_dir / "data").mkdir(exist_ok=True)
    (neg_dir / "data/lines.json").write_text(json.dumps({"duration": 15.0, "lines": [{"i": 0, "text": "test", "start": 0.0, "end": 15.0}]}), encoding="utf-8")
    try:
        cinematic_render.load_project_inputs(neg_dir, "highlighter", audio_dur=8.0)
        raise AssertionError("Expected ValueError for audio duration mismatch")
    except ValueError as exc:
        mismatch_err = str(exc)

    (neg_dir / "data/lines.json").write_text(json.dumps({"duration": 8.0, "lines": [{"i": 0, "text": "test", "start": 0.0, "end": 8.0}]}), encoding="utf-8")
    (neg_dir / "scene_plan.json").write_text(json.dumps({"scenes": [{"start": 0.0, "end": 12.0}]}), encoding="utf-8")
    try:
        cinematic_render.load_project_inputs(neg_dir, "highlighter", audio_dur=8.0)
        raise AssertionError("Expected ValueError for scene plan longer than narration")
    except ValueError as exc:
        scene_err = str(exc)

    (neg_dir / "scene_plan.json").write_text(json.dumps({"scenes": [{"start": 0.0, "end": 8.0, "title": "Fail Test"}]}), encoding="utf-8")
    fail_mp4 = neg_dir / "should_not_exist.mp4"
    try:
        cinematic_render.render_project(neg_dir, neg_dir / "voice.wav", fail_mp4, ffmpeg_bin="/bin/false")
        raise AssertionError("Expected RuntimeError on ffmpeg failure")
    except RuntimeError as exc:
        ffmpeg_err = str(exc)
    assert not fail_mp4.exists(), "Partial MP4 must not exist after FFmpeg failure"
    results.append({
        "id": "NEG-04..07",
        "name": "cinematic_render negative tests (empty, mismatch, scene>audio, ffmpeg fail)",
        "status": "PASS",
        "detail": {"empty": empty_err, "mismatch": mismatch_err, "scene": scene_err, "ffmpeg": ffmpeg_err[:80]},
    })

    # 11. Synthetic integration render: 6.0s Roman Hinglish video with generated media (not Gemini runtime E2E)
    tracemalloc.start()
    rp = work_dir / "render_roman_hinglish"
    if rp.exists():
        shutil.rmtree(rp)
    (rp / "audio").mkdir(parents=True)
    dur = 6.0
    make_synthetic_narration(rp / "audio/narration.wav", duration=dur)
    (rp / "script.json").write_text(
        json.dumps({"lines": [{"text": TEST_CASES["Test A"]}, {"text": TEST_CASES["Test B"]}]}, indent=2),
        encoding="utf-8",
    )
    (rp / "scene_plan.json").write_text(
        json.dumps({
            "style": "cinematic",
            "duration": dur,
            "scenes": [
                {"start": 0.0, "end": 3.0, "title": "System Alert", "beat": "reveal", "emotion": "curiosity", "sfx": [{"at": 0.55, "type": "page_turn", "dur": 0.5, "gain": 0.22}]},
                {"start": 3.0, "end": 6.0, "title": "Sleep Paralysis", "transition": "wipe", "emotion": "mystery"},
            ],
        }, indent=2),
        encoding="utf-8",
    )
    subprocess.run([sys.executable, str(SCRIPTS_DIR / "hindi_timing.py"), str(rp), "--audio", str(rp / "audio/narration.wav")], check=True)
    subprocess.run([sys.executable, str(SCRIPTS_DIR / "audio_pipeline.py"), "--project", str(rp), "--mood", "mystery"], check=True)
    generated_cues = json.loads((rp / "audio/sfx_cues.json").read_text(encoding="utf-8"))
    assert any(cue["type"] == "page_turn" and abs(cue["t"] - 0.55) < 0.01 for cue in generated_cues["cues"]), "Scene action Foley cue was not generated"
    assert not (rp / "audio/music.wav").exists(), "Music must remain off in the default SFX-only pipeline"
    assert audio_engine.probe_duration(rp / "audio/mix.wav") >= dur - 0.05, "SFX-only pipeline did not produce a full narration mix"
    for foley_type in ("paper", "page_turn", "object_place", "footstep", "door_creak"):
        foley = audio_engine.make_sfx(foley_type, 0.35, 91)
        assert len(foley) > 0 and np.isfinite(foley).all(), f"Invalid procedural Foley sound: {foley_type}"
    # Generate a short synthetic moving clip to exercise the new external-media path.
    clip_dir = rp / "media"
    clip_dir.mkdir(parents=True, exist_ok=True)
    clip_path = clip_dir / "synthetic_broll.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-f", "lavfi",
        "-i", "testsrc=size=320x240:rate=30:duration=3",
        "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(clip_path),
    ], check=True)
    gif_frames = [Image.new("RGB", (160, 120), (30 + i * 60, 70, 140)) for i in range(3)]
    gif_frames[0].save(clip_dir / "synthetic_animation.gif", save_all=True, append_images=gif_frames[1:], duration=300, loop=0, disposal=2)
    Image.new("RGB", (300, 200), (120, 80, 40)).save(clip_dir / "reference_still.png")
    # Tall images must remain fully visible in thumbnails; top and bottom markers
    # catch accidental center-cropping during the intake/contact-sheet stage.
    tall = Image.new("RGB", (100, 200), (80, 80, 80))
    ImageDraw.Draw(tall).rectangle([0, 0, 99, 19], fill=(240, 20, 20))
    ImageDraw.Draw(tall).rectangle([0, 180, 99, 199], fill=(20, 40, 240))
    tall.save(clip_dir / "tall_reference.png")
    (clip_dir / "unsupported_notes.txt").write_text("not a media asset", encoding="utf-8")
    subprocess.run([
        sys.executable, str(SCRIPTS_DIR / "media_intake.py"),
        "--project", str(rp), "--input", "media", "--sample-count", "3",
    ], check=True)
    inventory = json.loads((rp / "media_intake/media_inventory.json").read_text(encoding="utf-8"))
    assert inventory["file_count"] == 4 and inventory["usable_count"] == 4, json.dumps(inventory, indent=2)
    assert inventory["error_count"] == 0 and inventory["ignored_count"] == 1
    assert inventory["ignored_files"][0]["file"].endswith("unsupported_notes.txt")
    video_records = [record for record in inventory["files"] if record["kind"] == "video"]
    image_records = [record for record in inventory["files"] if record["kind"] == "image"]
    assert len(video_records) == 2 and all(len(record["sample_frames"]) == 3 for record in video_records)
    assert len(image_records) == 2 and all((rp / record["thumbnail"]).is_file() for record in image_records)
    tall_record = next(record for record in image_records if record["file"].endswith("tall_reference.png"))
    with Image.open(rp / tall_record["thumbnail"]) as thumb:
        assert thumb.getpixel((160, 2))[0] > 180, "Top of tall image was cropped"
        assert thumb.getpixel((160, 177))[2] > 180, "Bottom of tall image was cropped"
    assert (rp / inventory["contact_sheet"]).is_file()
    valid_manifest = {
        "clips": [{
            "file": "media/synthetic_broll.mp4",
            "start": 1.0,
            "end": 4.0,
            "source_start": 0.0,
            "focus_x": 0.65,
            "focus_y": 0.45,
        }]
    }
    (rp / "media_clips.json").write_text(json.dumps(valid_manifest, indent=2), encoding="utf-8")
    for bad_clip, expected in (
        ({**valid_manifest["clips"][0], "focus_x": float("nan")}, "Non-finite"),
        ({**valid_manifest["clips"][0], "source_start": 1.0}, "exceeds clip duration"),
        ({**valid_manifest["clips"][0], "end": 7.0}, "Invalid timeline"),
    ):
        (rp / "media_clips.json").write_text(json.dumps({"clips": [bad_clip]}), encoding="utf-8")
        try:
            cinematic_render.load_video_clips(rp, dur)
            raise AssertionError(f"Expected invalid clip manifest rejection: {bad_clip}")
        except ValueError as exc:
            assert expected.lower() in str(exc).lower(), str(exc)
    (rp / "media_clips.json").write_text(json.dumps(valid_manifest, indent=2), encoding="utf-8")
    r_res = cinematic_render.render_project(
        rp, rp / "audio/mix.wav", rp / "out/final.mp4", style="highlighter", look="charcoal", width=1080, height=1920, fps=30, srt_out=rp / "out/captions.srt"
    )
    subprocess.run([
        sys.executable, str(SCRIPTS_DIR / "qa_frames.py"),
        str(rp / "out/final.mp4"), str(rp / "out/qa_sheet.png"), "0.6", "2.0", "3.6", "5.2"
    ], check=True)
    results.append({"id": "SYNTHETIC-INTEGRATION-ROMAN-HINGLISH-VIDEO-OVERLAY", "name": "Synthetic 1080x1920 @ 30fps Roman Hinglish render with generated moving clip", "status": "PASS", "detail": r_res})

    # 12. Synthetic brand watermark + approved animation overlay; narration audio must remain untouched.
    brand_dir = rp / "branding"
    brand_dir.mkdir(parents=True, exist_ok=True)
    watermark = Image.new("RGBA", (420, 120), (0, 0, 0, 0))
    ImageDraw.Draw(watermark).rectangle([8, 8, 412, 112], fill=(240, 190, 30, 180))
    watermark.save(brand_dir / "test_watermark.png")
    (rp / "brand_config.json").write_text(json.dumps({
        "watermark": {
            "file": "branding/test_watermark.png",
            "height": 72,
            "opacity": 0.65,
            "position": "bottom-right",
            "margin": 48,
        },
        "animations": [
            {
                "file": "media/synthetic_broll.mp4",
                "start": 0.0,
                "end": 1.5,
                "height": 220,
                "position": "center",
                "approved": True,
            },
            {
                "file": "media/synthetic_broll.mp4",
                "start": 4.0,
                "end": 5.5,
                "height": 220,
                "position": "center",
                "approved": True,
            },
        ],
    }, indent=2), encoding="utf-8")
    branded = rp / "out/final_branded.mp4"
    brand_result = brand_overlay.apply_branding(rp, rp / "out/final.mp4", branded, Path("brand_config.json"))
    assert brand_result["status"] == "ok" and brand_result["animation_count"] == 2 and branded.is_file()
    assert brand_result["audio_codec"] == "aac" and abs(brand_result["duration_seconds"] - dur) < 0.12
    # Invalid/non-finite configuration must fail before FFmpeg is invoked.
    invalid_brand_configs = [
        {"watermark": "branding/test_watermark.png", "animations": []},
        {"watermark": None, "animations": [{"file": "media/synthetic_broll.mp4", "start": float("nan"), "end": 1.0, "approved": True}]},
        {"watermark": None, "animations": [{"file": "media/synthetic_broll.mp4", "start": 0.0, "end": dur + 0.01, "approved": True}]},
    ]
    for invalid_config in invalid_brand_configs:
        (rp / "brand_config.json").write_text(json.dumps(invalid_config), encoding="utf-8")
        try:
            brand_overlay.apply_branding(rp, rp / "out/final.mp4", rp / "out/invalid_branded.mp4", Path("brand_config.json"))
            raise AssertionError(f"Invalid brand config was accepted: {invalid_config}")
        except ValueError:
            pass
    (rp / "brand_config.json").write_text(json.dumps({"watermark": None, "animations": []}), encoding="utf-8")
    skipped_brand = brand_overlay.apply_branding(rp, rp / "out/final.mp4", rp / "out/should_skip.mp4", Path("brand_config.json"))
    assert skipped_brand["status"] == "skipped" and not (rp / "out/should_skip.mp4").exists()
    results.append({"id": "SYNTHETIC-BRANDING-OVERLAY", "name": "Synthetic watermark + approved MP4 animation overlay; audio/duration preserved; invalid config rejected", "status": "PASS", "detail": brand_result})

    # 13. Dropbox content-hash verification for staged brand assets.
    verify_root = work_dir / "brand_asset_verification"
    (verify_root / "logo").mkdir(parents=True, exist_ok=True)
    staged_logo = verify_root / "logo/master.png"
    staged_bytes = b"asset-test-0001"
    staged_logo.write_bytes(staged_bytes)
    test_manifest = work_dir / "brand_asset_test_manifest.json"
    test_manifest.write_text(json.dumps({
        "assets": [{
            "file": "logo/master.png",
            "expected_size": len(staged_bytes),
            "dropbox_content_hash": verify_brand_assets.dropbox_content_hash(staged_logo),
            "role": "test_logo",
        }]
    }), encoding="utf-8")
    verified_report = verify_brand_assets.verify_assets(test_manifest, verify_root)
    assert verified_report["counts"]["VERIFIED"] == 1 and verified_report["status"] == "ok"
    missing_report = verify_brand_assets.verify_assets(test_manifest, verify_root / "missing-root")
    assert missing_report["status"] == "incomplete" and missing_report["counts"]["MISSING"] == 1
    staged_logo.write_bytes(b"asset-test-0002")
    mismatch_report = verify_brand_assets.verify_assets(test_manifest, verify_root)
    assert mismatch_report["counts"]["HASH_MISMATCH"] == 1
    test_manifest.write_text(json.dumps({
        "assets": [{
            "file": "../outside.png", "expected_size": 1,
            "dropbox_content_hash": "0" * 64,
        }]
    }), encoding="utf-8")
    try:
        verify_brand_assets.verify_assets(test_manifest, verify_root)
        raise AssertionError("Brand asset path traversal must be rejected")
    except ValueError as exc:
        assert "relative path" in str(exc).lower() or "escapes" in str(exc).lower()
    results.append({"id": "REG-BRAND-ASSET-HASH", "name": "Dropbox block-hash verification, tamper detection and path safety", "status": "PASS"})

    # 14. Repository branding manifest must match the current approved asset set.
    repo_root = SCRIPTS_DIR.parent
    brand_manifest_path = repo_root / "brand_assets_manifest.example.json"
    brand_manifest = json.loads(brand_manifest_path.read_text(encoding="utf-8"))
    manifest_files = [entry["file"] for entry in brand_manifest["assets"]]
    assert len(manifest_files) == 6 and all(
        name.startswith(("logo/", "watermark/")) for name in manifest_files
    ), f"Static PNG manifest contains unexpected entries: {manifest_files}"
    obsolete_names = {
        "animations/SPARKEDGE_ELECTRIC_LOGO_REVEAL_PREVIEW-1.gif",
        "animations/Gemini_Generated_Gif_npeunnpeunnpeunn.gif",
        "video/video_20261128_000538.mp4",
    }
    assert not obsolete_names.intersection(manifest_files), "Superseded/rejected drafts must not be in the static asset manifest"
    approved_motion = {
        "Sparkedge logo 1 . 1 video.mp4",
        "intro for shorts.mp4",
        "outro for Shorts.mp4",
        "Spark edge GIF.gif",
    }
    motion_root = repo_root / "assets" / "branding"
    assert approved_motion.issubset({p.name for p in motion_root.iterdir() if p.is_file()}), "Current approved motion assets are missing"
    results.append({"id": "REG-BRAND-MANIFEST", "name": "Static asset manifest excludes superseded drafts and all four approved motion assets are present", "status": "PASS"})

    _, peak_mem = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    summary = {"peak_python_traced_mb": round(peak_mem / (1024 * 1024), 2), "results": results}
    (work_dir / "regression_results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.mkdtemp(prefix="sparkedge_reg_"))
    rep = run_all(out_dir)
    print(json.dumps(rep, indent=2))

