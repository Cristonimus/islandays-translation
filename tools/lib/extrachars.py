"""Support for characters that Shift-JIS cannot encode (é, ñ, ü, ß, œ ...).

Script text and Shift-JIS code strings must be encodable in cp932, but the game font contains glyphs
for many more characters (all of Latin-1 and some of Latin Extended-A). For every such character
that a translation uses, we borrow a rare kanji ("carrier"): the text is written with the carrier,
and the font's character map is changed so that the carrier's code point draws the wanted glyph.

Carriers are chosen from JIS level-2 kanji that appear in no translated text, so nothing visible is
lost. UTF-16 code strings don't need this (they reach the font as Unicode directly).

Characters with no glyph in the font fall back to their unaccented letter (with a build warning).
"""
import struct
import unicodedata

# punctuation without a glyph in the font -> closest one that exists
PUNCT = {'„': '“', '‚': '’', '‹': '<', '›': '>', '–': '-', '−': '-', '…': '...'}

MAP = {}        # wanted char -> carrier char (filled by plan())
FALLBACK = {}   # wanted char -> replacement when the font has no glyph


def _cp932_ok(ch):
    try:
        ch.encode('cp932')
        return True
    except UnicodeEncodeError:
        return False


def _editable_codes(font):
    """Code points whose cmap entry can be changed individually (direct-table or scan cmap blocks)."""
    d, out = font.d, set()
    for c in font.cmap_offs:
        cs, ce, method, nxt = struct.unpack_from('<HHHxxI', d, c)
        if method == 1:
            out.update(i for i in range(cs, ce + 1)
                       if struct.unpack_from('<H', d, c + 0xC + (i - cs) * 2)[0] != 0xFFFF)
        elif method == 2:
            n = struct.unpack_from('<H', d, c + 0xC)[0]
            out.update(struct.unpack_from('<H', d, c + 0xE + k * 4)[0] for k in range(n))
    return out


def plan(font, texts, warn):
    """Decide carriers for every non-cp932 character found in texts (iterable of strings)."""
    MAP.clear()
    FALLBACK.clear()
    used, wanted = set(), set()
    for t in texts:
        used.update(t)
        wanted.update(ch for ch in t if ord(ch) > 0x7e and not _cp932_ok(ch))
    if not wanted:
        return
    editable = _editable_codes(font)
    carriers = []
    for b1 in list(range(0x98, 0xA0)) + list(range(0xE0, 0xEB)):   # JIS level-2 kanji (SJIS 0x989F-0xEAA4)
        for b2 in list(range(0x40, 0x7F)) + list(range(0x80, 0xFD)):
            try:
                ch = bytes([b1, b2]).decode('cp932')
            except UnicodeDecodeError:
                continue
            if len(ch) == 1 and unicodedata.category(ch) == 'Lo' and ord(ch) in editable \
                    and ord(ch) in font.cmap_map and ch not in used:
                carriers.append(ch)
    carriers = carriers[::-1]               # rarest (last) first
    for ch in sorted(wanted):
        if ord(ch) in font.cmap_map:
            if not carriers:
                warn(f'no free carrier kanji left for {ch!r}')
                continue
            MAP[ch] = carriers.pop(0)
        else:
            base = PUNCT.get(ch) or ''.join(c for c in unicodedata.normalize('NFKD', ch) if not unicodedata.combining(c))
            FALLBACK[ch] = base if base and _cp932_ok(base) else '?'
            warn(f'font has no glyph for {ch!r} (U+{ord(ch):04X}); using {FALLBACK[ch]!r}')


def apply_text(s):
    """Replace planned characters with their carriers (call before cp932 encoding)."""
    if not MAP and not FALLBACK:
        return s
    return ''.join(MAP.get(c) or FALLBACK.get(c) or c for c in s)


def patch_font_cmap(data):
    """Point each carrier's code point at the glyph of the character it stands for."""
    if not MAP:
        return data
    from bcfnt import Font
    font = Font(data)
    d = font.d
    targets = {ord(car): font.cmap_map[ord(ch)] for ch, car in MAP.items()}
    for c in font.cmap_offs:
        cs, ce, method, nxt = struct.unpack_from('<HHHxxI', d, c)
        if method == 1:
            for code, g in targets.items():
                if cs <= code <= ce:
                    struct.pack_into('<H', d, c + 0xC + (code - cs) * 2, g)
        elif method == 2:
            n = struct.unpack_from('<H', d, c + 0xC)[0]
            for k in range(n):
                code = struct.unpack_from('<H', d, c + 0xE + k * 4)[0]
                if code in targets:
                    struct.pack_into('<HH', d, c + 0xE + k * 4, code, targets[code])
    return bytes(d)
