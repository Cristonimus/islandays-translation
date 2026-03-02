#!/usr/bin/env python3
"""
decode_for_translation.py
Usage:
  python3 decode_for_translation.py <input-file>

Produces: <input-file>.decoded.txt

Important:
Lines that contain game logic are emitted as RAWLINE, just ignore those dw.
"""
import sys
from pathlib import Path

if len(sys.argv) < 2:
    print("Usage: python3 decode_for_translation.py <input-file>")
    sys.exit(1)

in_path = Path(sys.argv[1])
if not in_path.exists():
    print("Input file not found:", in_path)
    sys.exit(1)

out_path = in_path.with_name(in_path.name + ".decoded.txt")
raw = in_path.read_bytes()

# Precompute shift_jis bytes for '選択肢' if possible
try:
    sak_pattern = "選択肢".encode("shift_jis")
except Exception:
    sak_pattern = None

def sjis_pair_to_char(b1, b2):
    try:
        return bytes([b1, b2]).decode("shift_jis")
    except Exception:
        return None

lines = raw.split(b'\r\n')
out_lines = []

for line_bytes in lines:
    # If line begins with semicolon (ASCII ';') -> treat as RAWLINE
    if len(line_bytes) > 0 and line_bytes.lstrip().startswith(b';'):
        hexstr = line_bytes.hex().upper()
        out_lines.append(f"{{{{RAWLINE:{hexstr}}}}}")
        continue

    # RAWLINE detection: contains SJIS '●' and either ASCII 'selection' or SJIS '選択肢'
    has_dot = b'\x81\x9C' in line_bytes
    has_selection = b'selection' in line_bytes.lower()
    has_sak = sak_pattern is not None and sak_pattern in line_bytes
    if has_dot and (has_selection or has_sak):
        hexstr = line_bytes.hex().upper()
        out_lines.append(f"{{{{RAWLINE:{hexstr}}}}}")
        continue

    # Otherwise decode byte-by-byte
    i = 0
    L = len(line_bytes)
    decoded_chars = []
    while i < L:
        b = line_bytes[i]
        # printable ASCII
        if 0x20 <= b <= 0x7E:
            decoded_chars.append(chr(b)); i += 1; continue
        # potential SJIS lead
        if (0x81 <= b <= 0x9F) or (0xE0 <= b <= 0xEF):
            if i+1 < L:
                ch = sjis_pair_to_char(b, line_bytes[i+1])
                if ch is None:
                    decoded_chars.append("{{%02X %02X}}" % (b, line_bytes[i+1]))
                else:
                    cp = ord(ch)
                    if 0xFF01 <= cp <= 0xFF5E:
                        decoded_chars.append(chr(cp - 0xFEE0))
                    elif cp == 0x3000:
                        decoded_chars.append(" ")
                    else:
                        decoded_chars.append(ch)
                i += 2
                continue
            else:
                decoded_chars.append("{{%02X}}" % b)
                i += 1
                continue
        # other single byte -> placeholder
        decoded_chars.append("{{%02X}}" % b)
        i += 1

    out_lines.append("".join(decoded_chars))

out_text = "\n".join(out_lines)
out_path.write_text(out_text, encoding="utf-8")
print("Wrote editable file:", out_path)
print("Note: RAW lines appear as {{RAWLINE:HEX...}} and must be left unchanged unless you know what you do.")
