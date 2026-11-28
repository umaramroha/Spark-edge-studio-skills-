#!/usr/bin/env python3
"""Lint script.json before building: python check_script.py <project>/script.json
Rules: text is ASCII Roman Hinglish / English (no Devanagari/emoji/non-ASCII);
optional caps chunks split by '|' have 1-3 words and exactly one *highlighted* word;
every chunk starts with a word that is spoken in that line; warns on very long lines."""
import json, re, sys

_NORM_RE = re.compile(r'[^a-z0-9]+')
_NON_ASCII_RE = re.compile(r'[^\x00-\x7F]')


def norm(w: str) -> str:
    return _NORM_RE.sub('', w.lower())


def validate_script(data: dict) -> list[str]:
    errors = []
    lines = data.get('lines')
    if not isinstance(lines, list) or not lines:
        return ['script.json: lines must be a non-empty list']
    for i, l in enumerate(lines):
        t = str(l.get('text', ''))
        if not t.strip():
            errors.append(f'L{i}: empty')
        elif not any(norm(w) for w in t.split()):
            errors.append(f'L{i}: no spoken words')
        if _NON_ASCII_RE.search(t):
            errors.append(f'L{i}: non-ASCII text (Devanagari/emoji) - use Roman Hinglish')
        if len(t.split()) > 16:
            errors.append(f'L{i}: {len(t.split())} words - split into 2 cuts')
        spoken = {norm(w) for w in t.split() if norm(w)}
        for c in (l.get('caps') or '').split('|'):
            c = c.strip()
            if not c:
                continue
            ws = c.split()
            stars = sum(1 for w in ws if '*' in w)
            if not 1 <= len(ws) <= 3:
                errors.append(f'L{i}: chunk "{c}" has {len(ws)} words (want 1-3)')
            if stars != 1:
                errors.append(f'L{i}: chunk "{c}" needs exactly one *word*')
            if norm(ws[0]) and norm(ws[0]) not in spoken and not norm(ws[0]).isdigit():
                errors.append(f'L{i}: chunk "{c}" does not start with a spoken word')
    return errors


if __name__ == '__main__':
    S = json.loads(open(sys.argv[1], encoding='utf-8').read())
    errs = validate_script(S)
    for e in errs:
        print(e)
    print('SCRIPT OK' if not errs else f'{len(errs)} problem(s)')
    sys.exit(1 if errs else 0)

