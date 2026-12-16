#!/usr/bin/env python3
"""Translation memory: tm.py fill <sheet-substring>...  -> prefill exact repeats of already translated lines.
Prints the lines that still need translating (with context markers)."""
import re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
SHEETS, TR = ROOT / 'work' / 'sheets', ROOT / 'translation' / 'script'


def sheet_lines(p):
    out = {}
    for l in p.read_text(encoding='utf-8').splitlines():
        m = re.match(r'\s*(\d+) \[([^\]]*)\] (.*)$', l)
        if m:
            out[int(m.group(1))] = (m.group(2), m.group(3))
    return out


def load_tr(p):
    if not p.exists():
        return {}
    return {int(l.split('\t')[0]): l.split('\t', 1)[1] for l in p.read_text(encoding='utf-8').splitlines() if l[:1].isdigit()}


def memory():
    mem = {}
    for t in TR.rglob('*.txt'):
        s = SHEETS / t.relative_to(TR)
        if not s.exists():
            continue
        sl, tr = sheet_lines(s), load_tr(t)
        for n, en in tr.items():
            if n in sl:
                mem.setdefault(sl[n][1], en)
    return mem


def fill(rel, mem):
    s = SHEETS / rel
    t = (TR / rel)
    sl, tr = sheet_lines(s), load_tr(t)
    added = 0
    for n, (tag, jp) in sorted(sl.items()):
        if n not in tr and jp in mem and len(jp) > 12:
            tr[n] = mem[jp]; added += 1
    if added:
        t.parent.mkdir(parents=True, exist_ok=True)
        head = [l for l in (t.read_text(encoding='utf-8').splitlines() if t.exists() else []) if l.startswith('#')]
        t.write_text('\n'.join(head + [f'{n}\t{e}' for n, e in sorted(tr.items())]) + '\n', encoding='utf-8')
    return added


if __name__ == '__main__':
    mem = memory()
    for pat in sys.argv[2:]:
        for s in sorted(SHEETS.rglob('*.txt')):
            rel = s.relative_to(SHEETS)
            if pat in str(rel):
                a = fill(rel, mem)
                if a: print(f'{rel}: prefilled {a}')


def subst_fill(src_rel, dst_rel, pairs):
    """Copy translations from src to dst where dst's Japanese equals src's with names swapped.
    pairs: [(jp_from, jp_to, en_from, en_to), ...]"""
    s_sheet, d_sheet = sheet_lines(SHEETS / src_rel), sheet_lines(SHEETS / dst_rel)
    s_tr, d_tr = load_tr(TR / src_rel), load_tr(TR / dst_rel)
    index = {}
    for n, (tag, jp) in s_sheet.items():
        if n in s_tr:
            k = jp
            for jf, jt, ef, et in pairs:
                k = k.replace(jf, jt)
            en = s_tr[n]
            for jf, jt, ef, et in pairs:
                en = en.replace(ef, et)
            index.setdefault(k, en)
    added = 0
    for n, (tag, jp) in d_sheet.items():
        if n not in d_tr and jp in index:
            d_tr[n] = index[jp]; added += 1
    t = TR / dst_rel
    t.write_text('\n'.join(f'{n}\t{e}' for n, e in sorted(d_tr.items())) + '\n', encoding='utf-8')
    return added
