#!/usr/bin/env python3
"""Estimate per-word start times for every scene, anchored to real pauses (Roman Hinglish / English).
Usage: word_timing.py scenes.json pauses.json out.json
NOTE: Word-level timestamps are ESTIMATED (character-weighted + pause-anchored), NOT exact forced alignment."""
import json, re, sys

_NORM_RE = re.compile(r'[^A-Za-z0-9]+')
_END_PUNCT = set(',.?!;:')


def word_weight(w):
    return float(len(_NORM_RE.sub('', w)) + 2 + (3 if (w and w[-1] in _END_PUNCT) else 0))


def run(sc, pz):
    B = sc['boundaries']
    if len(B) != len(sc['captions']) + 1:
        raise ValueError('boundaries length must equal len(captions) + 1')
    WT = []
    for n, txt in enumerate(sc['captions']):
        ws = [w for w in txt.split(' ') if w]
        st, en = float(B[n]), float(B[n + 1])
        if en <= st:
            raise ValueError(f'Invalid scene boundaries at index {n}: {st} >= {en}')
        if not ws:
            WT.append([])
            continue
        wt = [word_weight(w) for w in ws]
        pad = min(0.05, (en - st) * 0.1)

        def times(anch):
            pts = [(0, st + pad)] + sorted(anch.items()) + [(len(ws), en - pad)]
            out = []
            for (a, ta), (b, tb) in zip(pts, pts[1:]):
                tot = sum(wt[a:b]) or 1.0
                acc = 0.0
                for k in range(a, b):
                    out.append(ta + (tb - ta) * acc / tot)
                    acc += wt[k]
            return out

        base = times({})
        anch = {}
        used = set()
        last = st
        for k in [i + 1 for i, w in enumerate(ws[:-1]) if w and w[-1] in _END_PUNCT]:
            pred = base[k] - 0.05
            c = [
                (abs(p[0] - pred), p[0])
                for p in pz
                if p[1] >= 0.095 and st + 0.3 < p[0] < en - 0.3 and abs(p[0] - pred) < 0.9 and p[0] > last and p[0] not in used
            ]
            if c:
                _, t = min(c)
                anch[k] = t
                used.add(t)
                last = t
        res = [round(max(st, min(en, v)), 3) for v in times(anch)]
        for j in range(1, len(res)):
            if res[j] < res[j - 1]:
                res[j] = res[j - 1]
        WT.append(res)
    return WT


if __name__ == '__main__':
    sc = json.load(open(sys.argv[1], encoding='utf-8'))
    pz = json.load(open(sys.argv[2], encoding='utf-8'))
    json.dump(run(sc, pz), open(sys.argv[3], 'w', encoding='utf-8'))
    print('ok (estimated word timing)')

