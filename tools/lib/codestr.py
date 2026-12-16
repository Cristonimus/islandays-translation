"""Find Japanese UTF-16 strings in a 3DS code.bin and the instructions/pointers that reference them."""
import struct, re

BASE = 0x100000  # code.bin offset 0 is loaded at vaddr 0x100000 (segments are contiguous)


def jpchar(c):
    o = ord(c)
    return 0x3040 <= o <= 0x30ff or 0x4e00 <= o <= 0x9fff or 0xff00 <= o <= 0xffef or o in (0x3001, 0x3002, 0x300c, 0x300d, 0x3000)


def ok_char(c):
    o = ord(c)
    return jpchar(c) or 0x20 <= o < 0x7f or c in '\n…―・〜％＆■：' or 0x2000 <= o <= 0x26ff


def lvl1(c):
    try:
        b = c.encode('cp932')
    except UnicodeEncodeError:
        return False
    return len(b) == 2 and 0x88 <= b[0] <= 0x98


def scan_strings(code):
    out = []
    i, n = 0, len(code) - 2
    while i < n:
        j = i
        chars = []
        while j < n:
            u = code[j] | code[j + 1] << 8
            if u == 0:
                break
            c = chr(u)
            if not ok_char(c):
                chars = None
                break
            chars.append(c)
            j += 2
        if chars:
            s = ''.join(chars)
            kana = sum(1 for c in s if 0x3040 <= ord(c) <= 0x30ff)
            kan = [c for c in s if 0x4e00 <= ord(c) <= 0x9fff]
            if (kana >= 1 and kana + len(kan) >= len(s) * 0.4) or (len(kan) >= 2 and all(map(lvl1, kan)) and len(kan) >= len(s.strip()) * 0.6):
                out.append((i, s))
                i = j + 2
                continue
        i += 2
    return out


def arm_imm(word):
    rot = (word >> 8) & 0xF
    imm = word & 0xFF
    return ((imm >> (2 * rot)) | (imm << (32 - 2 * rot))) & 0xFFFFFFFF


def find_refs(code, text_size):
    """Return ({target_vaddr: [pointer file offsets]}, {target_vaddr: [(insn file offset, rd)]})."""
    ptrs, pcrel = {}, {}
    for o in range(0, len(code) - 3, 4):
        w = struct.unpack_from('<I', code, o)[0]
        if BASE <= w < BASE + len(code):
            ptrs.setdefault(w, []).append(o)
        if o < text_size:
            op = w & 0x0FFF0000
            if op in (0x028F0000, 0x024F0000):  # add/sub rd, pc, #imm
                imm = arm_imm(w)
                t = BASE + o + 8 + (imm if op == 0x028F0000 else -imm)
                pcrel.setdefault(t, []).append((o, (w >> 12) & 0xF))
    return ptrs, pcrel


def read_u16(code, o, limit=4096):
    out = []
    while o + 1 < len(code) and len(out) < limit:
        u = code[o] | code[o + 1] << 8
        if u == 0:
            return ''.join(out)
        out.append(chr(u))
        o += 2
    return None


def japanese(s):
    if not s or not all(map(ok_char, s)):
        return False
    kana = sum(1 for c in s if 0x3040 <= ord(c) <= 0x30ff)
    kan = [c for c in s if 0x4e00 <= ord(c) <= 0x9fff]
    if kana:
        return kana + len(kan) >= len(s.replace('\n', '')) * 0.3
    return len(kan) >= 2 and all(map(lvl1, kan))


def referenced_strings(code, text_size):
    """[(file_offset, string, [pointer offsets], [(insn offset, rd)])] for Japanese strings that are referenced."""
    ptrs, pcrel = find_refs(code, text_size)
    out = []
    for va in sorted(set(ptrs) | set(pcrel)):
        o = va - BASE
        if o % 2 or not (0 <= o < len(code)):
            continue
        s = read_u16(code, o)
        if japanese(s):
            out.append((o, s, ptrs.get(va, []), pcrel.get(va, [])))
    return out
