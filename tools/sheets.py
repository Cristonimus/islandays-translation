#!/usr/bin/env python3
"""Build Japanese context sheets for translators from work/src (run tools/extract.py first).

For every script_j text file, writes work/sheets/<dir>/<file>.txt listing each text line with its
physical line number (the id used by translation files), the speaker set by the command script,
whether it is voiced, and choice/branch markers. Also writes work/sheets/index.tsv with stats.
"""
import re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'work' / 'src' / 'Script'
OUT = ROOT / 'work' / 'sheets'


def read_lines(p):
    return p.read_bytes().split(b'\r\n')


def namelist():
    return [l.decode('cp932') for l in read_lines(SRC / 'script_j' / 'namelist.txt')]


def atoi(s):
    """Parse like C atoi (the engine tolerates trailing junk such as 'setname 6]')."""
    m = re.match(r'\s*(-?\d+)', s)
    return int(m.group(1)) if m else 0


def analyze_commands(cmd_path):
    """Return {line_no: info} with speaker ids, voice flags and choice labels."""
    info = {}
    name = None
    voice = False
    for raw in read_lines(cmd_path):
        l = raw.decode('cp932', 'replace').strip()
        if not l or l.startswith(';'):
            continue
        op, _, args = l.partition(' ')
        if op == 'setname':
            name = atoi(args)
        elif op == 'delname':
            name = None
        elif op == 'playvoice':
            voice = True
        elif op == 'settext':
            n = atoi(args)
            d = info.setdefault(n, {'names': set(), 'voice': False, 'choice': None})
            d['names'].add(name)
            d['voice'] |= voice
            voice = False
        elif op == 'selection':
            parts = [x.strip() for x in args.split(',')]
            for i in range(atoi(parts[0])):
                n = atoi(parts[1 + 2 * i])
                d = info.setdefault(n, {'names': set(), 'voice': False, 'choice': None})
                d['choice'] = parts[2 + 2 * i]
    return info


def main():
    names = namelist()
    OUT.mkdir(parents=True, exist_ok=True)
    idx = []
    for tf in sorted((SRC / 'script_j').rglob('*.txt')):
        if tf.name == 'namelist.txt':
            continue
        rel = tf.relative_to(SRC / 'script_j')
        cf = SRC / 'script' / rel
        info = analyze_commands(cf) if cf.exists() else {}
        out = []
        title = ''
        if cf.exists():
            for raw in read_lines(cf)[:4]:
                t = raw.decode('cp932', 'replace')
                if 'ev_' in t and '　' in t:
                    title = t.split('　', 1)[1].strip()
        out.append(f'# {rel.with_suffix("")}  {title}')
        chars = n_lines = 0
        for i, raw in enumerate(read_lines(tf), 1):
            s = raw.decode('cp932', 'replace')
            if not s:
                continue
            if s.startswith(';'):
                out.append(f'      {s}')
                continue
            d = info.get(i)
            if d and d['choice']:
                tag = '[CHOICE]'
            elif d:
                nm = '/'.join(names[n - 1] if n else '-' for n in sorted(d['names'], key=lambda x: x or 0))
                tag = f'[{nm}{"♪" if d["voice"] else ""}]'
            else:
                tag = '[unused]'
            out.append(f'{i:5d} {tag} {s.replace("br", "⏎")}')
            chars += len(s); n_lines += 1
        p = OUT / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text('\n'.join(out) + '\n', encoding='utf-8')
        idx.append((str(rel.with_suffix('')), n_lines, chars, title))
    with open(OUT / 'index.tsv', 'w', encoding='utf-8') as f:
        for r in idx:
            f.write('\t'.join(map(str, r)) + '\n')
    print(len(idx), 'sheets;', sum(r[1] for r in idx), 'lines;', sum(r[2] for r in idx), 'chars')


if __name__ == '__main__':
    main()
