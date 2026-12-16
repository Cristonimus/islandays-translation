#!/usr/bin/env python3
"""Extract everything the translation build needs from your own game dumps.

usage: python3 tools/extract.py [game_dir]

game_dir (default: ./game) must contain a decrypted Island Days base game (.cci/.3ds or .cia)
and the decrypted v1.1 update (.cia). Output goes to ./work/:
  work/base/romfs, work/base/code.bin   base game (v1.0)
  work/patch/romfs, work/patch/code.bin  update (v1.1)
  work/src/Script/...                    script files with the update merged over the base
"""
import sys, shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools' / 'lib'))
import extract3ds
from blz import blz_decompress


BASE_TID, UPDATE_TID = 0x0004000000120800, 0x0004000E00120800


def find_dumps(game_dir):
    base = upd = None
    for p in sorted(game_dir.iterdir()):
        if p.suffix.lower() not in ('.cci', '.3ds', '.cia'):
            continue
        tid = extract3ds.title_id(p)
        if tid == BASE_TID: base = p
        elif tid == UPDATE_TID: upd = p
        else: print(f'skipping {p.name}: title id {tid and hex(tid)} (encrypted or another game?)')
    return base, upd


def main():
    game_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'game'
    work = ROOT / 'work'
    base, upd = find_dumps(game_dir)
    if not base or not upd:
        sys.exit(f'Need base game and v1.1 update dumps in {game_dir} (found base={base}, update={upd})')
    print('base  :', base.name)
    print('update:', upd.name)
    for sub in ('base', 'patch', 'src'):
        shutil.rmtree(work / sub, ignore_errors=True)
    tmp = work / 'tmp'
    shutil.rmtree(tmp, ignore_errors=True)
    extract3ds.main(str(base), str(tmp / 'base'))
    extract3ds.main(str(upd), str(tmp / 'patch'))
    for name, part in (('base', 'p0'), ('patch', 'c0')):
        src = tmp / name / part
        if not src.exists():  # CIA base dumps use c0
            src = tmp / name / 'c0'
        dst = work / name
        dst.mkdir(parents=True)
        shutil.move(str(src / 'romfs'), str(dst / 'romfs'))
        shutil.copy(src / 'exheader.bin', dst / 'exheader.bin')
        (dst / 'code.bin').write_bytes(blz_decompress((src / 'exefs' / '.code').read_bytes()))
    shutil.rmtree(tmp)
    # merged script sources
    for f in (work / 'base' / 'romfs' / 'Script').rglob('*.txt'):
        rel = f.relative_to(work / 'base' / 'romfs')
        p = work / 'patch' / 'romfs' / rel
        out = work / 'src' / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(p if p.exists() else f, out)
    print('done ->', work)


if __name__ == '__main__':
    main()
