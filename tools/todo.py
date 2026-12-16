#!/usr/bin/env python3
"""Translation progress: todo.py [file-substring]  -> per-file counts and missing line ranges."""
import re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
SHEETS, TR = ROOT / 'work' / 'sheets', ROOT / 'translation' / 'script'
flt = sys.argv[1] if len(sys.argv) > 1 else ''
tot = done = 0
for s in sorted(SHEETS.rglob('*.txt')):
    rel = s.relative_to(SHEETS)
    ids = [int(m.group(1)) for l in s.read_text(encoding='utf-8').splitlines() if (m := re.match(r'\s*(\d+) ', l))]
    t = TR / rel
    have = {int(l.split('\t')[0]) for l in t.read_text(encoding='utf-8').splitlines() if l[:1].isdigit()} if t.exists() else set()
    miss = [i for i in ids if i not in have]
    tot += len(ids); done += len(ids) - len(miss)
    if flt and flt not in str(rel): continue
    if miss:
        rng, a = [], miss[0]
        for p, q in zip(miss, miss[1:] + [None]):
            if q is None or q != p + 1 and not (q - p < 60 and all(i in ids and i not in have or i not in ids for i in range(p, q))):
                rng.append(f'{a}-{p}' if a != p else str(a)); a = q
        print(f'{str(rel):28s} {len(ids)-len(miss):5d}/{len(ids):5d}  todo: {",".join(rng)}')
    elif flt:
        print(f'{str(rel):28s} done')
print(f'TOTAL {done}/{tot} lines ({100*done/tot:.1f}%)')
