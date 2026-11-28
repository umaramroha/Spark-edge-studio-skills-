#!/usr/bin/env python3
"""Production timing for Devanagari Hindi, Roman Hinglish, and mixed voiceovers, NO Whisper needed (works offline).
  python scripts/hindi_timing.py <project> --audio voiceover.mp3
Reads <project>/script.json (lines[{text,caps}], one line = one cut) and the REAL audio,
writes data/narration.wav, data/lines.json, data/words.json in the format the character styles expect.
Video length = audio length (never trimmed). Cuts snap to real pauses; commas/full stops/dandas anchor word times to pauses.
NOTE: Word-level timestamps produced here are ESTIMATED (pause-anchored + character-weighted), NOT exact forced alignment."""
import argparse, json, re, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from audio_pauses import pauses, speech_span

# Preserve ASCII alphanumerics and Devanagari letters/marks (excluding Danda U+0964 / Double Danda U+0965)
_NORM_RE = re.compile(r'[^a-z0-9\u0900-\u0963\u0966-\u097f]+')
_BASE_CHAR_RE = re.compile(r'[a-z0-9\u0904-\u0939\u0958-\u0961\u0966-\u096f\u0972-\u097f]')
_COMMA_PUNCT = set(',;:،؛')
_END_PUNCT = set('.?!।॥؟')


def norm(w: str) -> str:
    return _NORM_RE.sub('', w.lower())


def word_weight(w: str) -> float:
    n = norm(w)
    base = len(_BASE_CHAR_RE.findall(n))
    extra_marks = max(0, len(n) - base)
    eff_len = base + 0.35 * extra_marks
    punct_bonus = 3 if (w and w[-1] in _COMMA_PUNCT) else (5 if (w and w[-1] in _END_PUNCT) else 0)
    return max(1.0, eff_len) + 2.0 + punct_bonus


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project')
    ap.add_argument('--audio', required=True)
    ap.add_argument('--cuts', help='known line start times, comma separated (first line start can be omitted): locks cuts exactly')
    a = ap.parse_args()

    P = Path(a.project)
    S = json.loads((P / 'script.json').read_text(encoding='utf-8'))
    (P / 'data').mkdir(exist_ok=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a.audio, '-ac', '1', '-ar', '24000', str(P / 'data/narration.wav')], check=True)
    D = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', a.audio]))
    st, en = speech_span(a.audio)
    pz = pauses(a.audio)

    toks = [(w, i) for i, l in enumerate(S['lines']) for w in l['text'].split() if norm(w)]
    if not toks:
        raise SystemExit('No spoken tokens found in script.json')
    wt = [word_weight(w) for w, _ in toks]

    def times(anch):
        pts = [(0, st)] + sorted(anch.items()) + [(len(toks), en)]
        out = []
        for (x, tx), (y, ty) in zip(pts, pts[1:]):
            s = sum(wt[x:y]) or 1.0
            acc = 0.0
            for k in range(x, y):
                out.append(tx + (ty - tx) * acc / s)
                acc += wt[k]
        return out

    base = times({})
    brk = [k + 1 for k, (w, i) in enumerate(toks[:-1]) if (w and (w[-1] in _COMMA_PUNCT or w[-1] in _END_PUNCT)) or toks[k + 1][1] != i]
    cut = {k + 1 for k, (w, i) in enumerate(toks[:-1]) if toks[k + 1][1] != i}

    anch = {}
    used = set()
    last = st
    fixed = {}
    if a.cuts:
        cs = [float(x) for x in a.cuts.split(',')]
        cs = cs[-(len(S['lines']) - 1):] if len(cs) >= len(S['lines']) else cs
        starts = sorted(cut)
        fixed = dict(zip(starts, cs))

    for k in brk:
        if k in fixed:
            anch[k] = fixed[k]
            used.add(fixed[k])
            last = fixed[k]
            continue
        pred = base[k] - 0.05
        tol = 1.4 if k in cut else 0.8
        c = [
            (abs(p[0] - pred) - (1.5 * p[1] if k in cut else 0), p[0])
            for p in pz
            if p[1] >= 0.095 and st + 0.3 < p[0] < en - 0.3 and abs(p[0] - pred) < tol and p[0] > last and p[0] not in used
        ]
        if c:
            _, t = min(c)
            anch[k] = t
            used.add(t)
            last = t

    ts = times(anch)
    words = []
    for k, ((w, i), s) in enumerate(zip(toks, ts)):
        nxt = ts[k + 1] if k + 1 < len(ts) else en
        words.append({'w': w, 'line': i, 's': round(s, 3), 'e': round(s + 0.92 * (nxt - s), 3), 'estimated': True})

    lines = []
    for i, l in enumerate(S['lines']):
        ws = [w for w in words if w['line'] == i]
        s_t = lines[-1]['end'] if lines else st
        lines.append({'i': i, 'text': l['text'], 'start': ws[0]['s'] if ws else s_t, 'end': ws[-1]['e'] if ws else s_t})

    timing_source = 'cuts_plus_estimated_words' if a.cuts else 'estimated_pause_weighted'
    (P / 'data/lines.json').write_text(
        json.dumps({'duration': round(D, 3), 'timing_source': timing_source, 'is_exact_alignment': False, 'lines': lines}, ensure_ascii=False, indent=1),
        encoding='utf-8',
    )
    (P / 'data/words.json').write_text(json.dumps(words, ensure_ascii=False, indent=1), encoding='utf-8')
    (P / 'data/words.txt').write_text('\n'.join(f"{w['s']:7.2f} {w['e']:7.2f}  L{w['line']:<2d} {w['w']}" for w in words), encoding='utf-8')
    print(f'{len(lines)} lines, {len(words)} words, {len(anch)} anchors on real pauses, duration {D:.2f}s (= audio), timing_source={timing_source}.')


if __name__ == '__main__':
    main()

