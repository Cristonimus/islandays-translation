#!/usr/bin/env python3
"""DARC archive reader/writer (3DS)."""
import struct, sys
from pathlib import Path

def read_darc(data):
    assert data[:4] == b'darc'
    bom, hlen, ver, fsize, tab_off, tab_len, data_off = struct.unpack_from('<HHIIIII', data, 4)
    first = tab_off
    # root entry
    n_entries = struct.unpack_from('<I', data, first + 8)[0]
    name_base = first + n_entries * 12
    entries = []
    for i in range(n_entries):
        nameoff, off, size = struct.unpack_from('<III', data, first + i * 12)
        isdir = bool(nameoff & 0x01000000)
        nameoff &= 0xFFFFFF
        p = name_base + nameoff
        e = p
        while data[e:e+2] != b'\0\0': e += 2
        name = data[p:e].decode('utf-16le')
        entries.append((name, isdir, off, size))
    # rebuild paths
    files = []
    stack = []  # (name, end_index)
    for i, (name, isdir, off, size) in enumerate(entries):
        while stack and i >= stack[-1][1]: stack.pop()
        if isdir:
            stack.append((name, size))
        else:
            path = '/'.join(s[0] for s in stack if s[0] not in ('', '.')) 
            files.append(((path + '/' if path else '') + name, data[off:off+size], off))
    return entries, files

def extract(path, out):
    data = Path(path).read_bytes()
    entries, files = read_darc(data)
    out = Path(out)
    for name, blob, off in files:
        p = out / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(blob)
    return files

def rebuild(orig_data, replacements):
    """Rebuild a darc keeping the original entry order, replacing file contents by path."""
    entries, files = read_darc(orig_data)
    bom, hlen, ver, fsize, tab_off, tab_len, data_off = struct.unpack_from('<HHIIIII', orig_data, 4)
    table = bytearray(orig_data[tab_off:tab_off + tab_len])
    # map file entry index -> path
    paths = []
    stack = []
    for i, (name, isdir, off, size) in enumerate(entries):
        while stack and i >= stack[-1][1]: stack.pop()
        if isdir: stack.append((name, size)); paths.append(None)
        else:
            path = '/'.join(s[0] for s in stack if s[0] not in ('', '.'))
            paths.append((path + '/' if path else '') + name)
    # preserve original alignment: data placed in original order of offsets
    order = sorted([i for i, p in enumerate(paths) if p], key=lambda i: entries[i][2])
    out = bytearray(orig_data[:data_off])
    for i in order:
        name, isdir, off, size = entries[i]
        blob = replacements.get(paths[i], orig_data[off:off+size])
        al = 0x80 if paths[i].endswith(('.bclim', '.bcfnt')) else 4
        while len(out) % al: out.append(0)
        new_off = len(out)
        out += blob
        nameoff = struct.unpack_from('<I', table, i * 12)[0]
        struct.pack_into('<III', table, i * 12, nameoff, new_off, len(blob))
    out[tab_off:tab_off + tab_len] = table
    struct.pack_into('<I', out, 0xC, len(out))
    return bytes(out)

if __name__ == '__main__':
    for f in extract(sys.argv[1], sys.argv[2]): print(f[0], len(f[1]), hex(f[2]))
