#!/usr/bin/env python3
"""Create restrained, scene-boundary SFX cues from a SparkEdge scene plan.

This deliberately avoids word-level timing: cues are anchored to scene starts,
transitions and explicit narrative beats only. It does not download or synthesize
visual/audio assets; audio_engine.py renders the resulting cues offline.
"""
from __future__ import annotations
import argparse, json, math
from pathlib import Path

STYLE_DEFAULTS = {
    "documentary": {"transition": "whoosh", "reveal": "impact", "bed_mood": "documentary"},
    "night-file": {"transition": "whoosh", "reveal": "heartbeat", "bed_mood": "tension"},
    "inside-out": {"transition": "whoosh", "reveal": "pop", "bed_mood": "playful"},
    "paper-atlas": {"transition": "whoosh", "reveal": "shimmer", "bed_mood": "calm"},
    "stick-story": {"transition": "pop", "reveal": "pop", "bed_mood": "playful"},
    "notebook": {"transition": "whoosh", "reveal": "tick", "bed_mood": "documentary"},
    "deep-dive": {"transition": "whoosh", "reveal": "impact", "bed_mood": "tension"},
    "cinematic": {"transition": "whoosh", "reveal": "impact", "bed_mood": "documentary"},
}
MOOD_REVEAL = {
    "tense": "heartbeat", "mystery": "heartbeat", "serious": "impact",
    "surprise": "impact", "hopeful": "shimmer", "positive": "shimmer",
    "playful": "pop", "calm": "shimmer", "emotional": "pulse",
}
ALLOWED = {"whoosh", "impact", "heartbeat", "tick", "riser", "pulse", "shimmer", "pop", "paper", "page_turn", "object_place", "soft_place", "footstep", "door_creak"}


def finite_number(value, field, index):
    try: n = float(value)
    except (TypeError, ValueError): raise ValueError(f"scene[{index}].{field} must be a number")
    if not math.isfinite(n): raise ValueError(f"scene[{index}].{field} must be finite")
    return n


def make_cues(plan: dict) -> dict:
    scenes = plan.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("scene plan must contain a non-empty 'scenes' list")
    style = str(plan.get("style", "documentary")).strip().lower()
    defaults = STYLE_DEFAULTS.get(style, STYLE_DEFAULTS["documentary"])
    declared_duration = float(plan.get("duration", 0) or 0)
    parsed = []
    previous_end = 0.0
    for i, scene in enumerate(scenes):
        if not isinstance(scene, dict): raise ValueError(f"scene[{i}] must be an object")
        start = finite_number(scene.get("start", previous_end), "start", i)
        end = finite_number(scene.get("end"), "end", i)
        if start < 0 or end <= start: raise ValueError(f"scene[{i}] has invalid start/end")
        if i and start < previous_end - .02: raise ValueError(f"scene[{i}] overlaps previous scene")
        parsed.append((start, end, scene)); previous_end = end
    duration = max(declared_duration, parsed[-1][1])
    cues = []
    for i, (start, end, scene) in enumerate(parsed):
        transition = str(scene.get("transition", "cut" if i == 0 else "cut")).lower()
        emotion = str(scene.get("emotion", "neutral")).lower()
        emphasis = str(scene.get("beat", "")).lower()
        # Explicit visible/audible actions are the preferred source of Foley cues.
        # Each event time is relative to the scene start; invalid events fail closed.
        events = scene.get("sfx", [])
        if events is None:
            events = []
        if not isinstance(events, list):
            raise ValueError(f"scene[{i}].sfx must be a list")
        for j, event in enumerate(events):
            if not isinstance(event, dict):
                raise ValueError(f"scene[{i}].sfx[{j}] must be an object")
            typ = str(event.get("type", "")).strip().lower()
            if typ not in ALLOWED:
                raise ValueError(f"scene[{i}].sfx[{j}] has unsupported type: {typ}")
            rel = finite_number(event.get("at", 0), f"sfx[{j}].at", i)
            cue_dur = finite_number(event.get("dur", .45), f"sfx[{j}].dur", i)
            gain = finite_number(event.get("gain", .24), f"sfx[{j}].gain", i)
            pan = finite_number(event.get("pan", 0), f"sfx[{j}].pan", i)
            if rel < 0 or rel >= end - start or cue_dur <= 0 or not 0 <= gain <= 4 or not -1 <= pan <= 1:
                raise ValueError(f"scene[{i}].sfx[{j}] has out-of-range timing/gain/pan")
            cues.append({"t": round(start + rel, 3), "type": typ, "dur": cue_dur, "gain": gain, "pan": pan})
        # One restrained transition cue at a scene boundary; never on every cut.
        # Explicit story beats take priority over a generic transition at the same cut.
        has_story_beat = emphasis in {"reveal", "key_fact", "turning_point", "warning"}
        if has_story_beat:
            typ = MOOD_REVEAL.get(emotion, defaults["reveal"])
            cues.append({"t": round(min(start + .12, end - .05), 3), "type": typ, "dur": .48, "gain": .24})
        elif i > 0 and transition in {"wipe", "push", "whip", "zoom", "reveal"}:
            cues.append({"t": round(start, 3), "type": defaults["transition"], "dur": .42, "gain": .28})
        elif emphasis == "build" and end - start >= 2.0:
            cues.append({"t": round(max(start, end - 1.0), 3), "type": "riser", "dur": .9, "gain": .18})
    # Avoid dense cue clusters: keep at least 0.65 seconds between starts.
    filtered = []
    for cue in sorted(cues, key=lambda x: (x["t"], 0 if x["type"] in {"paper", "page_turn", "object_place", "soft_place", "footstep", "door_creak"} else 1)):
        is_foley = cue["type"] in {"paper", "page_turn", "object_place", "soft_place", "footstep", "door_creak"}
        if filtered and cue["t"] - filtered[-1]["t"] < .65 and not is_foley:
            continue
        if cue["type"] not in ALLOWED: continue
        filtered.append(cue)
    return {
        "duration": round(duration, 3),
        "style": style,
        "bed_mood": defaults["bed_mood"],
        "cues": filtered,
        "director_notes": [
            "Cues are aligned to scene boundaries or explicit story beats, not estimated word timestamps.",
            "Review cue loudness against the actual narration before final export.",
        ],
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--scene-plan", required=True, help="JSON scene plan")
    ap.add_argument("--out", default=None, help="Output cue JSON (default: beside scene plan)")
    args = ap.parse_args()
    src = Path(args.scene_plan)
    plan = json.loads(src.read_text(encoding="utf-8"))
    result = make_cues(plan)
    out = Path(args.out) if args.out else src.with_name("sfx_cues.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "ok", "style": result["style"], "duration": result["duration"], "cue_count": len(result["cues"]), "output": str(out)}, ensure_ascii=False))

if __name__ == "__main__":
    try: main()
    except Exception as exc:
        raise SystemExit(f"AUDIO CUE DIRECTOR ERROR: {exc}")

