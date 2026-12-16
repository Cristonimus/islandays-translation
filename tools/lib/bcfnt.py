import struct, sys
class Font:
    def __init__(self, data):
        self.d = d = bytearray(data)
        assert d[:4] == b'CFNT'
        hlen = struct.unpack_from('<H', d, 6)[0]
        o = hlen
        assert d[o:o+4] == b'FINF'
        self.ftype, self.line_feed, self.alter_idx = struct.unpack_from('<BBH', d, o+8)
        self.def_left, self.def_glyph_w, self.def_char_w, self.encoding = struct.unpack_from('<bBBB', d, o+0xC)
        self.tglp, self.cwdh, self.cmap = struct.unpack_from('<III', d, o+0x10)
        self.height, self.fwidth, self.ascent = struct.unpack_from('<BBB', d, o+0x1C)
        self.finf_off = o
        # TGLP
        t = self.tglp - 8
        self.tglp_off = t
        (self.cell_w, self.cell_h, self.baseline, self.max_char_w, self.sheet_size, self.n_sheets,
         self.sheet_fmt, self.cols, self.rows, self.sheet_w, self.sheet_h, self.sheet_data) = struct.unpack_from('<BBbBIHHHHHHI', d, t+8)
        # CWDH chain
        self.widths = {}
        c = self.cwdh
        while c:
            s, e, nxt = struct.unpack_from('<HHI', d, c)
            for i in range(s, e+1):
                self.widths[i] = struct.unpack_from('<bBB', d, c+8+(i-s)*3)
            c = nxt
        # CMAP chain
        self.cmap_map = {}
        self.cmap_offs = []
        c = self.cmap
        while c:
            cs, ce, method, nxt = struct.unpack_from('<HHHxxI', d, c)
            self.cmap_offs.append(c)
            if method == 0:
                off = struct.unpack_from('<H', d, c+0xC)[0]
                for i in range(cs, ce+1): self.cmap_map[i] = off + (i - cs)
            elif method == 1:
                for i in range(cs, ce+1):
                    g = struct.unpack_from('<H', d, c+0xC+(i-cs)*2)[0]
                    if g != 0xFFFF: self.cmap_map[i] = g
            elif method == 2:
                n = struct.unpack_from('<H', d, c+0xC)[0]
                for k in range(n):
                    code, g = struct.unpack_from('<HH', d, c+0xE+k*4)
                    self.cmap_map[code] = g
            c = nxt
    def width(self, ch):
        g = self.cmap_map.get(ord(ch), self.alter_idx)
        return self.widths.get(g, (self.def_left, self.def_glyph_w, self.def_char_w))
if __name__ == '__main__':
    f = Font(open(sys.argv[1], 'rb').read())
    print('type', f.ftype, 'h', f.height, 'w', f.fwidth, 'asc', f.ascent, 'lf', f.line_feed, 'alt', f.alter_idx, 'enc', f.encoding)
    print('cell', f.cell_w, f.cell_h, 'baseline', f.baseline, 'maxw', f.max_char_w, 'sheets', f.n_sheets, 'fmt', f.sheet_fmt, f.cols, f.rows, f.sheet_w, f.sheet_h)
    print('glyphs mapped', len(f.cmap_map))
    s = ''.join(chr(c) for c in range(0x20, 0x7f))
    print(''.join(c for c in s if ord(c) in f.cmap_map))
    print([(c, f.width(c)[2]) for c in s])
    for c in 'あ漢「」。、…―ー！？　’”“ｒｂ': print(c, ord(c) in f.cmap_map, f.width(c))
