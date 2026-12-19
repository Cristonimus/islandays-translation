#!/usr/bin/env python3
"""Package build/ into ready-to-copy folders.

usage: python3 tools/package.py [--install-azahar <azahar data dir>]

dist/luma/luma/titles/0004000000120800/{romfs/,code.ips}           -> copy 'luma' to the SD card root
dist/azahar/load/mods/0004000000120800/{romfs/,exefs/code.ips}      -> copy 'load' into Azahar's user dir
"""
import shutil, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
BUILD, DIST = ROOT / 'build', ROOT / 'dist'
TID = '0004000000120800'


def main():
    if not (BUILD / 'romfs').exists():
        sys.exit('run tools/build.py first')
    for sub in ('luma', 'azahar'):              # dist/cia (tools/cia.py) is kept
        shutil.rmtree(DIST / sub, ignore_errors=True)
    luma = DIST / 'luma' / 'luma' / 'titles' / TID
    shutil.copytree(BUILD / 'romfs', luma / 'romfs')
    shutil.copy(BUILD / 'code.ips', luma / 'code.ips')
    az = DIST / 'azahar' / 'load' / 'mods' / TID
    shutil.copytree(BUILD / 'romfs', az / 'romfs')
    (az / 'exefs').mkdir()
    shutil.copy(BUILD / 'code.ips', az / 'exefs' / 'code.ips')
    print('packaged ->', DIST)
    if '--install-azahar' in sys.argv:
        dst = Path(sys.argv[sys.argv.index('--install-azahar') + 1]) / 'load' / 'mods' / TID
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(az, dst)
        print('installed ->', dst)


if __name__ == '__main__':
    main()
