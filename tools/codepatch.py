"""Relocate translated UI strings inside the v1.1 code.bin (imported by tools/build.py).

translation/code_strings.tsv rows: <file offset>\t<u16|sjis>\t<English>\t# <Japanese>

* u16 strings are written as UTF-16LE (they go straight to layout text boxes, plain ASCII works).
* sjis strings are written as full-width Shift-JIS (rendered through the remapped font).
* Strings that fit are rewritten in place. Others move to free space: zero padding at the end of
  the text and rodata segments, plus slots vacated by other moved strings.
* Data pointers to a moved string are updated. PC-relative `add rd, pc, #imm` references become
  `ldr rd, [pc, #off]` reading a pointer stored in the old string's first aligned word.
"""
import struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / 'lib'))
from codestr import BASE, find_refs, read_u16
import extrachars


def load_rows(path):
    """{VERSION} in a string is replaced with the first line of translation/VERSION."""
    vf = path.parent / 'VERSION'
    version = vf.read_text(encoding='utf-8').split('\n')[0].strip() if vf.exists() else ''
    rows = []
    for ln in path.read_text(encoding='utf-8').splitlines():
        if not ln.strip() or ln.startswith('#'):
            continue
        f = ln.split('\t')
        rows.append((int(f[0], 16), f[1], f[2].replace('\\n', '\n').replace('{VERSION}', version)))
    return rows


def fullwidth(s):
    return ''.join('　' if c == ' ' else chr(ord(c) + 0xFEE0) if 0x21 <= ord(c) <= 0x7e else c for c in s)


def old_extent(code, off, enc):
    if enc == 'u16':
        s = read_u16(code, off)
        return off + (len(s) + 1) * 2
    return code.index(b'\0', off) + 1


class Pool:
    def __init__(self):
        self.free = []

    def add(self, a, b):
        if b > a:
            self.free.append([a, b])

    def coalesce(self):
        self.free.sort()
        merged = []
        for a, b in self.free:
            if merged and a <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        self.free = merged

    def alloc(self, n, align):
        self.free.sort(key=lambda x: x[1] - x[0])
        for iv in self.free:
            a = (iv[0] + align - 1) & ~(align - 1)
            if a + n <= iv[1]:
                iv[0] = a + n
                return a
        return None


def apply(code, tr_dir, warn, reserve_code=0):
    """Relocate translated strings. reserve_code bytes at the start of the usable .text padding are
    kept free for patch code (only .text is executable); returns that file offset."""
    code_at = 0x160048 + 0x200
    path = Path(tr_dir) / 'code_strings.tsv'
    if not path.exists():
        return code_at
    rows = load_rows(path)
    text_size = 0x160048  # v1.1 exheader text size (verified by build)
    ptrs, pcrel = find_refs(bytes(code), text_size)
    targets = sorted(set(ptrs) | set(pcrel))

    plan = []
    pool = Pool()
    # Segment padding, minus what Luma3DS writes there on real hardware *after* applying our IPS:
    # its LayeredFS hook payload (~0x114 bytes) at the end of .text and the 39-byte
    # "lf:/luma/titles/<tid>/romfs" path at the end of .rodata (loader/source/patcher.c,
    # findLayeredFsPayloadOffset). Emulators do LayeredFS natively, so they never showed this.
    pool.add(code_at + reserve_code, 0x161000)   # text segment padding (after reserved code)
    pool.add(0x1880a8 + 0x40, 0x189000)    # rodata segment padding
    for off, enc, en in rows:
        end = old_extent(code, off, enc)
        data = (en.encode('utf-16le') + b'\0\0') if enc == 'u16' else (fullwidth(extrachars.apply_text(en)).encode('cp932') + b'\0')
        va = BASE + off
        interior = [t for t in targets if va < t < BASE + end]
        p, q = ptrs.get(va, []), pcrel.get(va, [])
        if not p and not q:
            warn(f'code string {off:#x}: no references found, skipped')
            continue
        inplace = len(data) <= end - off and not interior
        plan.append((off, end, data, p, q, interior, inplace, en))
        if not inplace and not q and not interior:
            pool.add(off, end)      # vacated slot (pointer-only strings)

    pool.coalesce()
    placed = 0
    for off, end, data, p, q, interior, inplace, en in sorted(plan, key=lambda r: -len(r[2])):
        if inplace:
            code[off:end] = data + b'\0' * (end - off - len(data))
            placed += 1
            continue
        new = pool.alloc(len(data), 4)
        if new is None:
            warn(f'code string {off:#x} ({en[:30]!r}): out of space')
            continue
        code[new:new + len(data)] = data
        nva = BASE + new
        for po in p:
            struct.pack_into('<I', code, po, nva)
        if q:
            lit = (off + 3) & ~3
            if lit + 4 > end:
                warn(f'code string {off:#x}: no room for literal pointer')
                continue
            struct.pack_into('<I', code, lit, nva)
            for io, rd in q:
                w = struct.unpack_from('<I', code, io)[0]
                d = (BASE + lit) - (BASE + io + 8)
                if abs(d) > 4095:
                    warn(f'code string {off:#x}: literal out of range for insn {BASE + io:#x}')
                    continue
                ldr = (w & 0xF0000000) | 0x051F0000 | ((1 if d >= 0 else 0) << 23) | (rd << 12) | abs(d)
                struct.pack_into('<I', code, io, ldr)
            pool.add(lit + 4, end)   # the rest of the old slot is free for later (shorter) strings
        placed += 1
    left = sum(b - a for a, b in pool.free)
    print(f'code strings: {placed}/{len(rows)} placed, {left} bytes of free space left')
    return code_at
