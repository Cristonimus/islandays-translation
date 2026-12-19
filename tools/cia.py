#!/usr/bin/env python3
"""Build the translation as an installable update CIA, from your own decrypted v1.1 update CIA.

    python3 tools/cia.py            (after tools/build.py)

Output: dist/cia/IslandDays-EN-<version>-Update.cia. It replaces the official v1.1 update (title
0004000E00120800) and needs no LayeredFS: the update's RomFS holds every patched file, and the patched
executable reads any game file from there first (see OPEN_HOOK in build.py).

The CIA is decrypted ("NoCrypto") and fake-signed, like the input. That's what custom firmware
installs (FBI, etc.) and what Azahar accepts. Re-encrypting would need Nintendo's keys.
To uninstall, reinstall the official v1.1 update.
"""
import hashlib, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools')); sys.path.insert(0, str(ROOT / 'tools' / 'lib'))

UPDATE_TID = '0004000E00120800'
MEDIA = 0x200
BLOCK = 0x1000


def sha(b):
    return hashlib.sha256(b).digest()


def align(x, a):
    return (x + a - 1) // a * a


def pad(b, a):
    return b + b'\0' * (align(len(b), a) - len(b))


# ------------------------------------------------------------------ CIA input
def read_cia(path):
    d = Path(path).read_bytes()
    hs, typ, ver, cs, ts, tms, ms, cos = struct.unpack_from('<IHHIIIIQ', d, 0)
    o_cert = align(hs, 64); o_tik = align(o_cert + cs, 64); o_tmd = align(o_tik + ts, 64)
    o_con = align(o_tmd + tms, 64); o_meta = align(o_con + cos, 64)
    return dict(header=d[:hs], cert=d[o_cert:o_cert + cs], ticket=d[o_tik:o_tik + ts],
                tmd=d[o_tmd:o_tmd + tms], content=d[o_con:o_con + cos], meta=d[o_meta:o_meta + ms])


def find_update():
    for p in sorted((ROOT / 'game').glob('*.cia')):
        c = read_cia(p)
        if c['tmd'][0x140 + 0x4C:0x140 + 0x54].hex().upper() == UPDATE_TID:
            return p, c
    sys.exit(f'no decrypted v1.1 update CIA ({UPDATE_TID}) found in game/')


# ------------------------------------------------------------------ RomFS
def romfs_hash(parent, name):
    h = parent ^ 123456789
    for i in range(0, len(name), 2):
        h = ((h >> 5) | (h << 27)) & 0xFFFFFFFF
        h ^= name[i] | (name[i + 1] << 8)
    return h


def bucket_count(n):
    if n < 3:
        return 3
    if n < 19:
        return n | 1
    while any(n % p == 0 for p in (2, 3, 5, 7, 11, 13, 17)):
        n += 1
    return n


def build_level3(root):
    """RomFS level 3 (directory tree, file tree, data) from a directory on disk."""
    dirs, files = [], []                    # dirs: [path, name, parent idx]; files: [path, name, dir idx]

    def walk(path, name, parent):
        idx = len(dirs)
        dirs.append([path, name, parent])
        entries = sorted(path.iterdir(), key=lambda p: p.name)
        for p in entries:
            if p.is_file():
                files.append([p, p.name.encode('utf-16le'), idx])
        for p in entries:
            if p.is_dir():
                walk(p, p.name.encode('utf-16le'), idx)
    walk(Path(root), b'', 0)

    def dsize(n): return 0x18 + align(len(n), 4)
    def fsize(n): return 0x20 + align(len(n), 4)
    doff, o = [], 0
    for _, n, _ in dirs:
        doff.append(o); o += dsize(n)
    dmeta_len = o
    foff, o = [], 0
    for _, n, _ in files:
        foff.append(o); o += fsize(n)
    fmeta_len = o
    NONE = 0xFFFFFFFF

    # file data
    data, fdata = bytearray(), []
    for p, _, _ in files:
        data += b'\0' * (align(len(data), 0x10) - len(data))
        b = p.read_bytes()
        fdata.append((len(data), len(b)))
        data += b

    # links
    child = {i: [j for j in range(1, len(dirs)) if dirs[j][2] == i] for i in range(len(dirs))}
    dfiles = {i: [k for k in range(len(files)) if files[k][2] == i] for i in range(len(dirs))}
    nd, nf = bucket_count(len(dirs)), bucket_count(len(files))
    dtab, ftab = [NONE] * nd, [NONE] * nf
    dnext, fnext = [NONE] * len(dirs), [NONE] * len(files)
    for i, (_, n, par) in enumerate(dirs):
        b = romfs_hash(doff[par], n) % nd
        dnext[i], dtab[b] = dtab[b], doff[i]
    for k, (_, n, par) in enumerate(files):
        b = romfs_hash(doff[par], n) % nf
        fnext[k], ftab[b] = ftab[b], foff[k]

    dmeta = bytearray()
    for i, (_, n, par) in enumerate(dirs):
        sib = NONE
        if i:
            s = child[par]; j = s.index(i)
            sib = doff[s[j + 1]] if j + 1 < len(s) else NONE
        c, f = child[i], dfiles[i]
        dmeta += struct.pack('<6I', doff[par], sib, doff[c[0]] if c else NONE, foff[f[0]] if f else NONE,
                             dnext[i], len(n)) + pad(n, 4)
    fmeta = bytearray()
    for k, (_, n, par) in enumerate(files):
        s = dfiles[par]; j = s.index(k)
        sib = foff[s[j + 1]] if j + 1 < len(s) else NONE
        fmeta += struct.pack('<IIQQII', doff[par], sib, fdata[k][0], fdata[k][1], fnext[k], len(n)) + pad(n, 4)
    assert len(dmeta) == dmeta_len and len(fmeta) == fmeta_len

    o_dh = 0x28; o_dm = o_dh + 4 * nd; o_fh = o_dm + dmeta_len; o_fm = o_fh + 4 * nf
    o_data = align(o_fm + fmeta_len, 0x10)
    hdr = struct.pack('<10I', 0x28, o_dh, 4 * nd, o_dm, dmeta_len, o_fh, 4 * nf, o_fm, fmeta_len, o_data)
    l3 = hdr + struct.pack(f'<{nd}I', *dtab) + dmeta + struct.pack(f'<{nf}I', *ftab) + fmeta
    l3 += b'\0' * (o_data - len(l3))
    return bytes(l3 + data), len(files)


def hash_level(data):
    return b''.join(sha(pad(data[i:i + BLOCK], BLOCK)) for i in range(0, max(len(data), 1), BLOCK))


def build_romfs(root):
    """IVFC-wrapped RomFS: header + master hash, then level 3, level 1, level 2 (each block-aligned)."""
    l3, nfiles = build_level3(root)
    l2 = hash_level(l3)
    l1 = hash_level(l2)
    master = hash_level(l1)
    lo1 = 0; lo2 = align(lo1 + len(l1), BLOCK); lo3 = align(lo2 + len(l2), BLOCK)
    hdr = b'IVFC' + struct.pack('<II', 0x10000, len(master))
    for lo, lv in ((lo1, l1), (lo2, l2), (lo3, l3)):
        hdr += struct.pack('<QQI', lo, len(lv), 12) + b'\0' * 4
    hdr += struct.pack('<I', 0x5C)
    head = pad(hdr, 0x60) + master
    out = pad(pad(head, BLOCK) + l3, BLOCK)
    out = pad(out + l1, BLOCK) + l2
    out = pad(out, MEDIA)
    hash_region = align(len(head), MEDIA)
    return out, hash_region, nfiles


# ------------------------------------------------------------------ ExeFS
def build_exefs(files):
    """files: [(name, data)] in order."""
    hdr = bytearray(0x200); body = bytearray()
    for i, (name, data) in enumerate(files):
        struct.pack_into('<8sII', hdr, i * 16, name.encode(), len(body), len(data))
        hdr[0xC0 + (9 - i) * 0x20:0xC0 + (10 - i) * 0x20] = sha(data)
        body += pad(data, MEDIA)
    return bytes(hdr + body)


def read_exefs(ncch):
    off = struct.unpack_from('<I', ncch, 0x1A0)[0] * MEDIA
    out = []
    for i in range(10):
        name, fo, fs = struct.unpack_from('<8sII', ncch, off + i * 16)
        if fs:
            out.append((name.rstrip(b'\0').decode(), ncch[off + 0x200 + fo:off + 0x200 + fo + fs]))
    return out


# ------------------------------------------------------------------ NCCH
def region(ncch, field):
    o, s = struct.unpack_from('<II', ncch, field)
    return ncch[o * MEDIA:(o + s) * MEDIA]


def build_ncch(orig, code, romfs_dir):
    hdr = bytearray(orig[:0x200])
    exh = bytearray(orig[0x200:0xA00])          # extended header + access descriptor
    exh[0xD] &= ~1                               # .code is stored uncompressed
    exefs = build_exefs([('.code', code)] + [(n, d) for n, d in read_exefs(orig) if n != '.code'])
    romfs, romfs_hash_region, nfiles = build_romfs(romfs_dir)
    logo, plain = region(orig, 0x198), region(orig, 0x190)

    out = bytearray(hdr) + exh
    def place(data, a=MEDIA):
        nonlocal out
        out += b'\0' * (align(len(out), a) - len(out))
        o = len(out); out += data
        return o // MEDIA, len(data) // MEDIA
    lo = place(logo) if logo else (0, 0)
    po = place(plain) if plain else (0, 0)
    eo = place(exefs)
    ro = place(romfs, BLOCK)
    struct.pack_into('<I', out, 0x104, len(out) // MEDIA)
    out[0x160:0x180] = sha(exh[:0x400])
    struct.pack_into('<II', out, 0x190, *po)
    struct.pack_into('<II', out, 0x198, *lo)
    struct.pack_into('<III', out, 0x1A0, *eo, 1)
    struct.pack_into('<III', out, 0x1B0, *ro, romfs_hash_region // MEDIA)
    out[0x1C0:0x1E0] = sha(exefs[:MEDIA])
    out[0x1E0:0x200] = sha(romfs[:romfs_hash_region])
    out[0x18F] = (out[0x18F] | 0x04) & ~0x01     # NoCrypto, no fixed key
    return bytes(out), nfiles


# ------------------------------------------------------------------ CIA output
def title_version(s):
    """'v2.3' -> 2.3.0 encoded as major<<10 | minor<<4 | micro."""
    parts = [int(x) for x in s.strip().lstrip('vV').split('.')] + [0, 0]
    return parts[0] << 10 | parts[1] << 4 | parts[2]


def build_cia(src, content, version):
    tmd = bytearray(src['tmd']); h = 0x140
    struct.pack_into('>H', tmd, h + 0x9C, version)
    chunks = h + 0xC4 + 0x900
    struct.pack_into('>Q', tmd, chunks + 8, len(content))
    tmd[chunks + 0x10:chunks + 0x30] = sha(content)
    n = struct.unpack_from('>H', tmd, h + 0x9E)[0]
    tmd[h + 0xC4 + 4:h + 0xC4 + 0x24] = sha(bytes(tmd[chunks:chunks + 0x30 * n]))   # info record 0
    tmd[h + 0xA4:h + 0xC4] = sha(bytes(tmd[h + 0xC4:h + 0xC4 + 0x900]))
    tik = bytearray(src['ticket'])
    struct.pack_into('>H', tik, 0x140 + 0xA6, version)
    hdr = bytearray(src['header'])
    struct.pack_into('<IIIIQ', hdr, 0x08, len(src['cert']), len(tik), len(tmd), len(src['meta']), len(content))
    out = bytearray(hdr)
    for part in (src['cert'], tik, tmd, content, src['meta']):
        out += b'\0' * (align(len(out), 64) - len(out)) + part
    return bytes(out)


def main():
    import build
    ver_s = (ROOT / 'translation' / 'VERSION').read_text().strip()
    romfs_dir = ROOT / 'build' / 'romfs'
    if not romfs_dir.exists():
        sys.exit('run tools/build.py first')
    path, src = find_update()
    code = build.build_code(cia=True)
    if build.warnings:
        sys.exit('build warnings:\n' + '\n'.join(build.warnings))
    ncch, nfiles = build_ncch(src['content'], code, romfs_dir)
    version = title_version(ver_s)
    if version <= struct.unpack_from('>H', src['tmd'], 0x140 + 0x9C)[0]:
        sys.exit(f'version {ver_s} is not newer than the official update')
    cia = build_cia(src, ncch, version)
    out = ROOT / 'dist' / 'cia' / f'IslandDays-EN-{ver_s}-Update.cia'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(cia)
    print(f'{out.relative_to(ROOT)}: {len(cia) / 1e6:.1f} MB, {nfiles} files, title version {version} '
          f'({version >> 10}.{version >> 4 & 63}.{version & 15}), from {path.name}')


if __name__ == '__main__':
    main()
