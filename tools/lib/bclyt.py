"""BCLYT helpers: section iteration, text-pane listing and patching."""
import struct, sys
from pathlib import Path
def sections(d):
    hlen = struct.unpack_from('<H', d, 6)[0]; n = struct.unpack_from('<I', d, 0x10)[0]
    o = hlen
    for _ in range(n):
        mag = d[o:o+4]; size = struct.unpack_from('<I', d, o+4)[0]
        yield mag, o, size
        o += size
def txt1(d):
    fonts=[]
    for mag,o,size in sections(d):
        if mag==b'fnl1':
            n=struct.unpack_from('<I',d,o+8)[0]
            for i in range(n):
                no=struct.unpack_from('<I',d,o+12+i*4)[0]
                p=o+12+no; e=d.index(b'\0',p); fonts.append(d[p:e].decode())
        if mag==b'txt1':
            name=d[o+0xC:o+0x24].rstrip(b'\0').decode('ascii','replace')
            # CTR txt1: pane(0x4C) then: buflen u16, strlen u16, matid u16, fontid u16, ...
            base=o
            buflen,strlen,mat,font=struct.unpack_from('<HHHH',d,o+0x4C)
            textoff=struct.unpack_from('<I',d,o+0x4C+0x0C)[0]
            s=d[o+textoff:o+textoff+strlen].decode('utf-16le','replace') if strlen else ''
            yield name, buflen, strlen, fonts[font] if font<len(fonts) else font, s
def set_pane(data, name, width=None, tx=None):
    d = bytearray(data)
    for mag, o, size in sections(d):
        if mag in (b'txt1', b'pan1', b'pic1') and d[o+0xC:o+0x24].rstrip(b'\0').decode() == name:
            if width is not None: struct.pack_into('<f', d, o + 0x44, width)
            if tx is not None: struct.pack_into('<f', d, o + 0x24, tx)
    return bytes(d)
def set_bufsize(data, sizes):
    """sizes: {pane_name: new_buf_bytes}"""
    d = bytearray(data)
    for mag, o, size in sections(d):
        if mag == b'txt1':
            name = d[o+0xC:o+0x24].rstrip(b'\0').decode()
            if name in sizes:
                struct.pack_into('<H', d, o + 0x4C, sizes[name])
    return bytes(d)

if __name__=='__main__':
  for p in sorted(Path(sys.argv[1]).rglob('*.bclyt')):
    d=p.read_bytes()
    for t in txt1(d):
      print(p.relative_to(sys.argv[1]), *t, sep=' | ')
