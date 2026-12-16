import struct, sys
def blz_decompress(data):
    data = bytearray(data)
    enc_and_hdr, off_size_inc = struct.unpack_from('<II', data, len(data) - 8)
    hdr_len = enc_and_hdr >> 24
    enc_len = enc_and_hdr & 0xFFFFFF
    out_len = len(data) + off_size_inc
    out = bytearray(out_len)
    out[:len(data)] = data
    src = len(data) - hdr_len
    dst = out_len
    end = len(data) - enc_len
    while src > end:
        src -= 1; flags = data[src]
        for _ in range(8):
            if src <= end: break
            if flags & 0x80:
                src -= 2
                v = data[src] | (data[src+1] << 8)
                n = ((v >> 12) & 0xF) + 3
                disp = (v & 0xFFF) + 3
                for _ in range(n):
                    dst -= 1
                    out[dst] = out[dst + disp]
            else:
                src -= 1; dst -= 1
                out[dst] = data[src]
            flags <<= 1
    return bytes(out)
if __name__ == '__main__':
    open(sys.argv[2], 'wb').write(blz_decompress(open(sys.argv[1], 'rb').read()))
