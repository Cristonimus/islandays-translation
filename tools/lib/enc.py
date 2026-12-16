"""English -> game Shift-JIS encoding (full-width codes; font remaps them to proportional glyphs)."""
def to_game(s):
    out = []; dq = False
    for ch in s:
        if ch == ' ': out.append('　')
        elif ch == "'": out.append('’')
        elif ch == '"': out.append('”' if dq else '“'); dq = not dq
        elif 0x21 <= ord(ch) <= 0x7e: out.append(chr(ord(ch) + 0xFEE0))
        else: out.append(ch)
    return ''.join(out)
def encode(s):
    return to_game(s).encode('cp932')
if __name__ == '__main__':
    bad = [chr(c) for c in range(0x21, 0x7f) if c not in (0x22, 0x27) and not (lambda ch: (ch.encode('cp932', 'ignore') != b''))(chr(c + 0xFEE0))]
    print('unencodable fullwidth:', bad)
