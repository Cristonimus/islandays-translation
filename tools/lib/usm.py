"""CRI USM (Sofdec2) container: read chunks, patch @UTF header values, swap video frames.

Layout of ID_OP.usm (the only movie in the game):
  CRID (@UTF table: one row for the file, one per stream: filesize, avbps, minbuf, ...)
  @SFV/@SFA header chunks (VIDEO_HDRINFO / AUDIO_HDRINFO), "#HEADER END" markers,
  @SFV VIDEO_SEEKINFO (byte offset + frame id of every keyframe chunk), "#METADATA END",
  then interleaved data chunks: one @SFV chunk per video frame (MPEG-1, decode order) and
  @SFA chunks (ADX), and "#CONTENTS END" markers.
Every chunk is padded so its total length is a multiple of 32.
"""
import struct

ALIGN = 32


class Chunk:
    __slots__ = ('sig', 'head', 'payload', 'pad')

    def __init__(self, sig, head, payload, pad=None):
        # head = chunk bytes 8 .. 8+header size; pad = original padding (None: align to 32)
        self.sig, self.head, self.payload, self.pad = sig, head, payload, pad

    @property
    def dtype(self):
        return self.head[7]

    def build(self):
        hoff = struct.unpack('>H', self.head[0:2])[0]
        body = len(self.payload) + hoff
        pad = self.pad if self.pad is not None else (-(8 + body)) % ALIGN
        head = self.head[0:2] + struct.pack('>H', pad) + self.head[4:]
        return self.sig + struct.pack('>I', body + pad) + head + self.payload + b'\0' * pad


def read(data):
    out, o = [], 0
    while o < len(data):
        sig = data[o:o + 4]
        size, = struct.unpack('>I', data[o + 4:o + 8])
        hoff, pad = struct.unpack('>HH', data[o + 8:o + 12])
        out.append(Chunk(sig, data[o + 8:o + 8 + hoff], data[o + 8 + hoff:o + 8 + size - pad], pad))
        o += 8 + size
    return out


# ---------------------------------------------------------------- @UTF tables
_TYPES = {0: 'B', 1: 'b', 2: 'H', 3: 'h', 4: 'I', 5: 'i', 6: 'Q', 7: 'q', 8: 'f', 0xA: 'str', 0xB: 'data'}


def utf_fields(buf, off=0):
    """Return (table name, [ {column: (position in buf, struct format, value)} per row ])."""
    assert buf[off:off + 4] == b'@UTF'
    base = off + 8
    _, rows_off, str_off, data_off, name_off, ncols, rowlen, nrows = struct.unpack('>HHIIIHHI', buf[base:base + 24])

    def s(o):
        p = base + str_off + o
        return buf[p:buf.index(b'\0', p)].decode()

    cols, p = [], base + 24
    for _ in range(ncols):
        fl = buf[p]
        nm = s(struct.unpack('>I', buf[p + 1:p + 5])[0])
        p += 5
        t, storage = _TYPES[fl & 0xF], fl & 0xF0
        if storage == 0x30:                       # constant: value stored in the schema
            p += 8 if t == 'data' else 4 if t == 'str' else struct.calcsize('>' + t)
        cols.append((nm, t, storage))
    rows = []
    for r in range(nrows):
        q, row = base + rows_off + r * rowlen, {}
        for nm, t, storage in cols:
            if storage != 0x50:
                continue
            n = 8 if t == 'data' else 4 if t == 'str' else struct.calcsize('>' + t)
            if t not in ('str', 'data'):
                row[nm] = (q, '>' + t, struct.unpack('>' + t, buf[q:q + n])[0])
            q += n
        rows.append(row)
    return s(name_off), rows


def utf_set(buf, field, value):
    pos, fmt, _ = field
    struct.pack_into(fmt, buf, pos, value)


# ---------------------------------------------------------------- MPEG-1 elementary stream
def split_frames(es):
    """Split an MPEG-1 video elementary stream into one byte string per picture (decode order).
    Sequence/GOP headers go with the picture that follows them; the sequence end code stays on
    the last picture (same split as the original file)."""
    starts, i = [], 0
    while True:
        i = es.find(b'\x00\x00\x01', i)
        if i < 0:
            break
        starts.append((i, es[i + 3]))
        i += 3
    cuts, pending = [], None
    for pos, code in starts:
        if code in (0xB3, 0xB8):              # sequence header / GOP header
            if pending is None:
                pending = pos
        elif code == 0x00:                     # picture start
            cuts.append(pending if pending is not None else pos)
            pending = None
    cuts.append(len(es))
    return [es[cuts[k]:cuts[k + 1]] for k in range(len(cuts) - 1)]


def picture_type(frame):
    i = frame.find(b'\x00\x00\x01\x00')
    return '?IPB'[(frame[i + 5] >> 3) & 7]


# ---------------------------------------------------------------- rebuild
def replace_video(orig, frames):
    """Return a new USM with the video data chunks' payloads replaced by `frames` (same count,
    decode order). Audio chunks are copied untouched; CRID sizes/bitrates and the seek table
    are recomputed."""
    chunks = read(orig)
    vdata = [c for c in chunks if c.sig == b'@SFV' and c.dtype == 0]
    if len(vdata) != len(frames):
        raise ValueError(f'frame count {len(frames)} != {len(vdata)}')
    for c, f in zip(vdata, frames):
        c.payload, c.pad = f, None
    # lay out and remember where every video frame chunk starts
    out, offs = bytearray(), []
    for c in chunks:
        if c.sig == b'@SFV' and c.dtype == 0:
            offs.append(len(out))
        out += c.build()
    keyframes = [i for i, f in enumerate(frames) if picture_type(f) == 'I']
    # patch the tables in place (their sizes don't change)
    o = 0
    for c in chunks:
        raw_len = len(c.build())
        if c.sig in (b'@SFV', b'CRID') and c.dtype in (1, 3):
            hoff = struct.unpack('>H', c.head[0:2])[0]
            start = o + 8 + hoff
            name, rows = utf_fields(out, start)
            if name == 'VIDEO_SEEKINFO':
                if len(rows) != len(keyframes):
                    raise ValueError(f'{len(keyframes)} keyframes, seek table has {len(rows)}')
                for row, k in zip(rows, keyframes):
                    utf_set(out, row['ofs_byte'], offs[k])
                    utf_set(out, row['ofs_frmid'], k)
            elif name == 'CRIUSF_DIR_STREAM':
                video_bytes = sum(len(f) for f in frames)
                seconds = len(frames) / 30
                file_row, video_row = rows[0], rows[1]
                vbps = int(video_bytes * 8 / seconds)                  # original rounds down
                utf_set(out, file_row['filesize'], len(out))
                utf_set(out, video_row['filesize'], video_bytes)
                utf_set(out, video_row['avbps'], vbps)
                # the file's bitrate is the sum of the streams' bitrates
                utf_set(out, file_row['avbps'], vbps + sum(r['avbps'][2] for r in rows[2:]))
                utf_set(out, video_row['minbuf'], max(video_row['minbuf'][2], max(len(f) for f in frames)))
            elif name == 'VIDEO_HDRINFO':
                biggest = max(len(c2.build()) for c2 in vdata)
                utf_set(out, rows[0]['ixsize'], max(rows[0]['ixsize'][2], biggest))
        o += raw_len
    return bytes(out)
