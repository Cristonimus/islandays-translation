#!/usr/bin/env python3
"""Extract RomFS (and ExeFS) from decrypted CCI / CIA files."""
import struct, sys, os
from pathlib import Path

MU = 0x200

def u32(b, o): return struct.unpack_from('<I', b, o)[0]
def u64(b, o): return struct.unpack_from('<Q', b, o)[0]

def read_at(f, off, size):
    f.seek(off); return f.read(size)

def extract_romfs(f, base, out):
    hdr = read_at(f, base, 0x60)
    assert hdr[:4] == b'IVFC', hdr[:4]
    master_hash_size = u32(hdr, 0x08)
    lv3_block = u32(hdr, 0x4C)
    bs = 1 << lv3_block
    lv3_off = (0x60 + master_hash_size + bs - 1) & ~(bs - 1)
    L3 = base + lv3_off
    h = read_at(f, L3, 0x28)
    hl, dh_o, dh_l, dm_o, dm_l, fh_o, fh_l, fm_o, fm_l, fd_o = struct.unpack('<10I', h)
    dmeta = read_at(f, L3 + dm_o, dm_l)
    fmeta = read_at(f, L3 + fm_o, fm_l)
    count = 0
    def name_of(meta, off, name_off_field):
        nlen = u32(meta, off + name_off_field)
        return meta[off + name_off_field + 4: off + name_off_field + 4 + nlen].decode('utf-16le')
    def walk_dir(doff, path):
        nonlocal count
        parent, sib, child, ffile, nxt, nlen = struct.unpack_from('<6I', dmeta, doff)
        name = dmeta[doff+0x18: doff+0x18+nlen].decode('utf-16le')
        p = path / name if name else path
        p.mkdir(parents=True, exist_ok=True)
        fo = ffile
        while fo != 0xFFFFFFFF:
            fparent, fsib = struct.unpack_from('<2I', fmeta, fo)
            data_off = u64(fmeta, fo + 8); data_size = u64(fmeta, fo + 0x10)
            fnlen = u32(fmeta, fo + 0x1C)
            fname = fmeta[fo+0x20: fo+0x20+fnlen].decode('utf-16le')
            (p / fname).write_bytes(read_at(f, L3 + fd_o + data_off, data_size))
            count += 1
            fo = fsib
        c = child
        while c != 0xFFFFFFFF:
            walk_dir(c, p)
            c = struct.unpack_from('<6I', dmeta, c)[1]
    walk_dir(0, out)
    return count

def extract_ncch(f, base, out):
    h = read_at(f, base, 0x200)
    assert h[0x100:0x104] == b'NCCH', h[0x100:0x104]
    flags = h[0x188:0x190]
    print(' NCCH title', hex(u64(h, 0x118)), 'program', hex(u64(h, 0x150)), 'flags7', hex(flags[7]))
    exefs_o, exefs_s = u32(h, 0x1A0) * MU, u32(h, 0x1A4) * MU
    romfs_o, romfs_s = u32(h, 0x1B0) * MU, u32(h, 0x1B4) * MU
    out.mkdir(parents=True, exist_ok=True)
    if exefs_s:
        eh = read_at(f, base + exefs_o, 0x200)
        for i in range(10):
            n = eh[i*16:i*16+8].rstrip(b'\0').decode()
            if not n: continue
            o, s = u32(eh, i*16+8), u32(eh, i*16+12)
            d = out / 'exefs'; d.mkdir(exist_ok=True)
            (d / n).write_bytes(read_at(f, base + exefs_o + 0x200 + o, s))
    if romfs_s:
        n = extract_romfs(f, base + romfs_o, out / 'romfs')
        print(' romfs files:', n)
    # exheader
    (out / 'exheader.bin').write_bytes(read_at(f, base + 0x200, 0x800))

def main(path, out):
    out = Path(out)
    with open(path, 'rb') as f:
        h = read_at(f, 0, 0x200)
        if h[0x100:0x104] == b'NCSD':
            for i in range(8):
                o, s = u32(h, 0x120 + i*8) * MU, u32(h, 0x124 + i*8) * MU
                if s:
                    print('partition', i, hex(o), hex(s))
                    extract_ncch(f, o, out / f'p{i}')
        else:  # CIA
            hs, typ, ver, cs, tks, tmds, ms, cont = struct.unpack_from('<IHHIIIIQ', h, 0)
            al = lambda x: (x + 63) & ~63
            off = al(hs) + al(cs) + al(tks) + al(tmds)
            print('CIA content at', hex(off), 'size', hex(cont))
            # content may hold several NCCHs; walk them
            i = 0; o = off
            while o < off + cont:
                hh = read_at(f, o, 0x200)
                if hh[0x100:0x104] != b'NCCH': break
                size = u32(hh, 0x104) * MU
                extract_ncch(f, o, out / f'c{i}')
                o += al(size); i += 1

def first_ncch_offset(f):
    h = read_at(f, 0, 0x200)
    if h[0x100:0x104] == b'NCSD':
        return u32(h, 0x120) * MU
    hs, typ, ver, cs, tks, tmds, ms, cont = struct.unpack_from('<IHHIIIIQ', h, 0)
    al = lambda x: (x + 63) & ~63
    return al(hs) + al(cs) + al(tks) + al(tmds)

def title_id(path):
    with open(path, 'rb') as f:
        o = first_ncch_offset(f)
        h = read_at(f, o, 0x200)
        if h[0x100:0x104] != b'NCCH':
            return None
        return u64(h, 0x118)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
