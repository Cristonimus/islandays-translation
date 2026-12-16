#!/usr/bin/env python3
"""Build a Citra/Azahar CTM movie from a simple script.
Script lines:  <seconds> [buttons...]  [touch=x,y]
buttons: a b x y l r start select up down left right
'#' comments.  Each poll = pad record + touch record, 234 polls/s.
"""
import struct, sys
RATE = 234
BITS = dict(a=0,b=1,select=2,start=3,right=4,left=5,up=6,down=7,r=8,l=9,x=10,y=11)
PROGRAM_ID = 0x0004000000120800
def build(lines):
    recs = bytearray(); n = 0
    for line in lines:
        line = line.split('#')[0].strip()
        if not line: continue
        parts = line.split()
        secs = float(parts[0]); mask = 0; touch = None
        for p in parts[1:]:
            if p.startswith('touch='):
                x, y = map(int, p[6:].split(',')); touch = (x, y)
            else: mask |= 1 << BITS[p]
        polls = max(1, round(secs * RATE))
        for _ in range(polls):
            recs += struct.pack('<BHhh', 0, mask, 0, 0)
            if touch: recs += struct.pack('<BHHB', 1, touch[0], touch[1], 1) + b'\0'
            else: recs += struct.pack('<BHHB', 1, 0, 0, 0) + b'\0'
            n += 1
    hdr = bytearray(256)
    hdr[0:4] = b'CTM\x1b'
    struct.pack_into('<Q', hdr, 4, PROGRAM_ID)
    struct.pack_into('<Q', hdr, 32, 0)          # clock init time
    struct.pack_into('<Q', hdr, 40, 1234)       # id
    struct.pack_into('<I', hdr, 80, 0)          # rerecords
    struct.pack_into('<Q', hdr, 84, n)          # input count
    struct.pack_into('<q', hdr, 92, 0)          # timing base
    return bytes(hdr) + bytes(recs)
if __name__ == '__main__':
    src = open(sys.argv[1]).read().splitlines()
    open(sys.argv[2], 'wb').write(build(src))
