#!/usr/bin/env python3
"""Lint script.json before building: python check_script.py <project>/script.json
Supports Devanagari Hindi, Roman Hinglish, and Mixed scripts.
Rules: non-empty lines with spoken words; optional caps chunks split by '|' have 1-3 words and exactly one *highlighted* word;
every chunk starts with a word that is spoken in that line; warns on very long lines."""
import json, re, sys

_NORM_RE = re.compile(r'[^a-z0-9\u0900-\u0963\u0966-\u097f]+')


def norm(w: str) -> str:
    return _NORM_RE.sub('', w.lower())


S = json.loads(open(sys.argv[1], encoding='utf-8').read())
bad = 0
for i, l in enumerate(S['lines']):
    t = l['text']
    if not t.strip():
        print(f'L{i}: empty')
        bad += 1
    elif not any(norm(w) for w in t.split()):
        print(f'L{i}: no spoken words')
        bad += 1
    if len(t.split()) > 16:
        print(f'L{i}: {len(t.split())} words - consider splitting into 2 cuts')
    spoken = {norm(w) for w in t.split() if norm(w)}
    for c in (l.get('caps') or '').split('|'):
        c = c.strip()
        if not c:
            continue
        ws = c.split()
        stars = sum(1 for w in ws if '*' in w)
        if not 1 <= len(ws) <= 3:
            print(f'L{i}: chunk "{c}" has {len(ws)} words (want 1-3)')
            bad += 1
        if stars != 1:
            print(f'L{i}: chunk "{c}" needs exactly one *word*')
            bad += 1
        if norm(ws[0]) and norm(ws[0]) not in spoken and not norm(ws[0]).isdigit():
            print(f'L{i}: chunk "{c}" does not start with a spoken word')
            bad += 1

print('SCRIPT OK' if not bad else f'{bad} problem(s)')
sys.exit(1 if bad else 0)

