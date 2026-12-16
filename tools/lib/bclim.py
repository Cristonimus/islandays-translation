"""BCLIM decode/encode (formats: L8, A8, LA4, LA8, RGB565, RGB8, RGBA5551, RGBA4, RGBA8, L4, A4)."""
import struct
import numpy as np
from PIL import Image
BPP = {0:8,1:8,2:8,3:16,4:16,5:16,6:24,7:16,8:16,9:32,10:4,11:8,12:4,13:4}
def _morton():
    m = np.zeros(64, dtype=np.int64)
    for i in range(64):
        x = y = 0
        for b in range(3):
            x |= ((i >> (2*b)) & 1) << b
            y |= ((i >> (2*b+1)) & 1) << b
        m[i] = y * 8 + x
    return m
MORTON = _morton()
def info(d):
    w, h, fmt = struct.unpack_from('<HHI', d, len(d) - 0x14 + 8)
    return w, h, fmt
def _pow2(n):
    p = 8
    while p < n: p *= 2
    return p
def decode(d):
    w, h, fmt = info(d)
    W, H = _pow2(w), _pow2(h)
    bpp = BPP[fmt]
    n = W * H
    raw = np.frombuffer(d[:n * bpp // 8], dtype=np.uint8)
    if fmt == 9:   px = raw.reshape(-1, 4)[:, ::-1]            # stored ABGR -> RGBA
    elif fmt == 6: px = np.concatenate([raw.reshape(-1, 3)[:, ::-1], np.full((n,1),255,np.uint8)], 1)
    elif fmt in (5, 7, 8, 3):
        v = raw.view('<u2').astype(np.uint32)
        if fmt == 5:
            r = (v >> 11) & 31; g = (v >> 5) & 63; b = v & 31
            px = np.stack([r*255//31, g*255//63, b*255//31, np.full_like(v,255)], 1)
        elif fmt == 7:
            r=(v>>11)&31; g=(v>>6)&31; b=(v>>1)&31; a=v&1
            px = np.stack([r*255//31, g*255//31, b*255//31, a*255], 1)
        elif fmt == 8:
            r=(v>>12)&15; g=(v>>8)&15; b=(v>>4)&15; a=v&15
            px = np.stack([r*17, g*17, b*17, a*17], 1)
        else:  # LA8: low byte A, high byte L
            a = v & 255; l = v >> 8
            px = np.stack([l, l, l, a], 1)
        px = px.astype(np.uint8)
    elif fmt == 0: px = np.stack([raw, raw, raw, np.full_like(raw,255)], 1)
    elif fmt == 1: px = np.stack([np.full_like(raw,255)]*3 + [raw], 1)
    elif fmt == 2:
        l = (raw >> 4) * 17; a = (raw & 15) * 17
        px = np.stack([l, l, l, a], 1).astype(np.uint8)
    elif fmt in (12, 13):
        lo = raw & 15; hi = raw >> 4
        v = np.stack([lo, hi], 1).reshape(-1) * 17
        v = v.astype(np.uint8)
        px = np.stack([v,v,v,np.full_like(v,255)],1) if fmt == 12 else np.stack([np.full_like(v,255)]*3+[v],1)
    else:
        raise NotImplementedError(fmt)
    # untile
    tiles = px.reshape(H // 8, W // 8, 64, 4)
    out = np.zeros((H // 8, W // 8, 64, 4), np.uint8)
    out[:, :, MORTON, :] = tiles
    img = out.reshape(H // 8, W // 8, 8, 8, 4).transpose(0, 2, 1, 3, 4).reshape(H, W, 4)
    return Image.fromarray(img[:h, :w] if True else img, 'RGBA'), (W, H)
def encode(img, orig):
    """Encode RGBA image into the same format/size as the original bclim bytes."""
    w, h, fmt = info(orig)
    W, H = _pow2(w), _pow2(h)
    full = np.zeros((H, W, 4), np.uint8)
    a = np.asarray(img.convert('RGBA'))
    full[:a.shape[0], :a.shape[1]] = a[:H, :W]
    t = full.reshape(H // 8, 8, W // 8, 8, 4).transpose(0, 2, 1, 3, 4).reshape(H // 8, W // 8, 64, 4)
    t = t[:, :, MORTON, :].reshape(-1, 4).astype(np.uint32)
    r, g, b, al = t[:, 0], t[:, 1], t[:, 2], t[:, 3]
    if fmt == 9: data = t[:, ::-1].astype(np.uint8).tobytes()
    elif fmt == 5: data = (((r*31+127)//255) << 11 | ((g*63+127)//255) << 5 | ((b*31+127)//255)).astype('<u2').tobytes()
    elif fmt == 8: data = (((r+8)//17) << 12 | ((g+8)//17) << 8 | ((b+8)//17) << 4 | ((al+8)//17)).astype('<u2').tobytes()
    elif fmt == 7: data = (((r*31+127)//255) << 11 | ((g*31+127)//255) << 6 | ((b*31+127)//255) << 1 | (al >= 128)).astype('<u2').tobytes()
    elif fmt == 3: data = ((((r+g+b)//3) << 8) | al).astype('<u2').tobytes()
    elif fmt == 2: data = (((((r+g+b)//3)+8)//17) << 4 | ((al+8)//17)).astype(np.uint8).tobytes()
    elif fmt == 1: data = al.astype(np.uint8).tobytes()
    elif fmt == 0: data = ((r+g+b)//3).astype(np.uint8).tobytes()
    else: raise NotImplementedError(fmt)
    footer_len = len(orig) - (W * H * BPP[fmt] // 8)
    return data + orig[len(orig) - footer_len:]
