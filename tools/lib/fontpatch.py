import struct, sys
from bcfnt import Font
def patch_font(data):
    f = Font(data); d = f.d
    for c in f.cmap_offs:
        cs, ce, method, nxt = struct.unpack_from('<HHHxxI', d, c)
        if cs == 0xFF01 and method == 0:
            struct.pack_into('<H', d, c + 0xC, 0x21)   # fullwidth ! .. ~ -> ASCII glyphs
        if method == 2:
            n = struct.unpack_from('<H', d, c + 0xC)[0]
            for k in range(n):
                code, g = struct.unpack_from('<HH', d, c + 0xE + k * 4)
                if code == 0x3000: struct.pack_into('<HH', d, c + 0xE + k * 4, code, 0x20)  # ideographic space -> space
                if code == 0x2019: struct.pack_into('<HH', d, c + 0xE + k * 4, code, 0x27)  # ’ -> '
    return bytes(d)
