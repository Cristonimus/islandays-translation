#!/usr/bin/env python3
"""
encode_for_game.py
Usage:
  python3 encode_for_game.py <decoded-file>

Produces: <decoded-file>.patched

Behavior:
- Lines that are exact {{RAWLINE:HEX...}} are presserved as the way they originally were.
- Single quotes removed for consistensy, ASCII double-quotes and Japanese 「」 normalized to 「」,
  spaces -> ideographic space U+3000, ASCII printable -> fullwidth, placeholders {{HH}} are raw bytes.
- If a processed line would exceed MAX_VISIBLE (68) visible chars, it is trimmed to 68, if a line has 68 characters, the game crashes.
  The encoder logs trimmed line numbers and the trimmed string.
"""
import sys, re
from pathlib import Path

MAX_VISIBLE = 68

if len(sys.argv) < 2:
    print("Usage: python3 encode_for_game.py <decoded-file>")
    sys.exit(1)

src = Path(sys.argv[1])
if not src.exists():
    print("Decoded file not found:", src)
    sys.exit(1)

out = src.with_name(src.name.replace(".decoded.txt", "") + ".patched")
text = src.read_text(encoding="utf-8")

rawline_re = re.compile(r'^\{\{RAWLINE:([0-9A-Fa-f]+)\}\}$')
placeholder_re = re.compile(r'\{\{([0-9A-Fa-f]{2}(?:\s+[0-9A-Fa-f]{2})*)\}\}')

# single-quote variants to strip
strip_chars = {"'", "`", "\u2018", "\u2019"}

def normalize_quotes_segment(s):
    """
    Normalize only ASCII double-quote " and Japanese 「 」 into properly paired Japanese quotes.
    Other quote-like chars are left alone (single quotes were removed earlier).
    """
    out = []
    open_q = False
    for ch in s:
        if ch == '"':
            out.append("「" if not open_q else "」")
            open_q = not open_q
        elif ch == '「':
            out.append("「"); open_q = True
        elif ch == '」':
            out.append("」"); open_q = False
        else:
            out.append(ch)
    if open_q:
        out.append("」")
    return "".join(out)

def transform_segment(seg):
    # remove single-quote variants
    seg = "".join(ch for ch in seg if ch not in strip_chars)
    # normalize double quotes + japanese quotes to paired 「」
    seg = normalize_quotes_segment(seg)
    # convert ASCII space -> ideographic space
    seg = seg.replace(" ", "\u3000")
    # convert printable ASCII 0x21..0x7E to fullwidth (excluding space)
    out_chars = []
    for ch in seg:
        cp = ord(ch)
        if 0x21 <= cp <= 0x7E:
            out_chars.append(chr(cp + 0xFEE0))
        else:
            out_chars.append(ch)
    return "".join(out_chars)

def measure_and_trim(line, max_visible=MAX_VISIBLE):
    """
    Count visible characters after transform, where each {{HH...}} placeholder counts as 1 visible char.
    Trim the line so visible <= max_visible, preserving placeholders intact where possible.
    Returns (trimmed_line, was_trimmed, visible_before_trim_estimate).
    """
    visible = 0
    parts = []
    pos = 0
    for m in placeholder_re.finditer(line):
        seg = line[pos:m.start()]
        seg_conv = transform_segment(seg)
        for ch in seg_conv:
            if visible < max_visible:
                parts.append(ch)
                visible += 1
            else:
                return ("".join(parts), True, visible + len(seg_conv))
        # placeholder token counts as one visible char
        token = m.group(0)
        if visible < max_visible:
            parts.append(token)
            visible += 1
        else:
            return ("".join(parts), True, visible + 1)
        pos = m.end()
    # tail
    tail = line[pos:]
    tail_conv = transform_segment(tail)
    for ch in tail_conv:
        if visible < max_visible:
            parts.append(ch)
            visible += 1
        else:
            return ("".join(parts), True, visible + len(tail_conv))
    return ("".join(parts), False, visible)

out_bytes = bytearray()
lines = text.splitlines()
line_no = 0

for line in lines:
    line_no += 1
    stripped = line.strip()
    mraw = rawline_re.match(stripped)
    if mraw:
        hexstr = mraw.group(1)
        try:
            line_bytes = bytes.fromhex(hexstr)
        except Exception:
            print(f"Warning: RAWLINE hex invalid on line {line_no}. Falling back to encoding text.")
            conv = transform_segment(line)
            try:
                out_bytes.extend(conv.encode("shift_jis"))
            except UnicodeEncodeError:
                out_bytes.extend(conv.encode("cp932", errors="replace"))
            out_bytes.extend(b'\r\n')
            continue
        out_bytes.extend(line_bytes)
        out_bytes.extend(b'\r\n')
        continue

    # Measure & trim if needed
    trimmed_line, was_trimmed, visible_len = measure_and_trim(line, MAX_VISIBLE)
    if was_trimmed:
        print(f"⚠️ Line {line_no} trimmed: original visible > {MAX_VISIBLE}.")
        print(f"   -> Trimmed (keeps placeholders): {trimmed_line!r}")

    # Now encode trimmed_line, converting placeholders to raw bytes
    pos = 0
    for m in placeholder_re.finditer(trimmed_line):
        seg = trimmed_line[pos:m.start()]
        seg_conv = transform_segment(seg)
        try:
            seg_b = seg_conv.encode("shift_jis")
        except UnicodeEncodeError:
            seg_b = seg_conv.encode("cp932", errors="replace")
            print(f"Warning: replacement encoding in line {line_no} segment.")
        out_bytes.extend(seg_b)
        for hx in m.group(1).split():
            out_bytes.append(int(hx, 16))
        pos = m.end()
    tail = trimmed_line[pos:]
    tail_conv = transform_segment(tail)
    try:
        tail_b = tail_conv.encode("shift_jis")
    except UnicodeEncodeError:
        tail_b = tail_conv.encode("cp932", errors="replace")
        print(f"Warning: replacement encoding in line {line_no} tail.")
    out_bytes.extend(tail_b)
    out_bytes.extend(b'\r\n')

out.write_bytes(bytes(out_bytes))
print("Wrote patched file:", out)
print("Encoding complete. Trim warnings (if any) were printed above.")
