#!/usr/bin/env python3
"""Print a context sheet (Japanese script with speakers/choices), optionally with translations.

usage: view.py <sheet> [from] [to] [--todo] [--ref DIR]
  <sheet>     path under work/sheets, e.g. 01SK/ev_sk003  (.txt optional)
  from, to    line range to print
  --todo      only lines that translation/script/<sheet> does not translate yet
  --ref DIR   also print the matching line from another translation folder (e.g. a copy of the
              English translation/script), indented under the Japanese line
"""
import sys, re
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent


def load(path):
    if not path.exists():
        return {}
    return {int(l.split('\t')[0]): l.split('\t', 1)[1] for l in path.read_text(encoding='utf-8').splitlines()
            if l[:1].isdigit() and '\t' in l}


argv = sys.argv[1:]
ref_dir = None
if '--ref' in argv:
    i = argv.index('--ref')
    ref_dir = Path(argv[i + 1])
    del argv[i:i + 2]
todo = '--todo' in argv
argv = [a for a in argv if a != '--todo']
rel = argv[0] if argv[0].endswith('.txt') else argv[0] + '.txt'
lo = int(argv[1]) if len(argv) > 1 else 0
hi = int(argv[2]) if len(argv) > 2 else 10**9
sheet = ROOT / 'work' / 'sheets' / rel
have = load(ROOT / 'translation' / 'script' / rel) if todo else {}
ref = load(ref_dir / rel) if ref_dir else {}
cur = 0
for line in sheet.read_text(encoding='utf-8').splitlines():
    m = re.match(r'\s*(\d+) ', line)
    if m:
        cur = int(m.group(1))
    if lo <= cur <= hi and not line.startswith('#'):
        if todo and (cur in have or not m):
            continue
        print(line)
        if m and cur in ref:
            print(f'{"":>6} = {ref[cur]}')
