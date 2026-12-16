#!/usr/bin/env python3
"""Build the English patch from work/ (game data) + translation/ (English text & assets).

usage: python3 tools/build.py [--strict]

Outputs:
  build/romfs/...                 LayeredFS files
  build/code.ips                  executable patch for the v1.1 update code
  build/report.txt                pagination statistics and warnings
"""
import re, sys, struct, shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools' / 'lib'))
sys.path.insert(0, str(ROOT / 'tools'))
from darc import read_darc, rebuild
from fontpatch import patch_font
import extrachars
from bcfnt import Font
from bclyt import set_bufsize, set_pane
from bclim import encode as bclim_encode
from PIL import Image

WORK = ROOT / 'work'
SRC = WORK / 'src' / 'Script'
TR = ROOT / 'translation'
OUT = ROOT / 'build'

# ---- engine limits (see docs/TRANSLATING.md) ----
PAGE_UNITS = 68      # max characters per page, each line break counts as 1
CHOICE_CHARS = 22    # max characters per choice
NAME_CHARS = 9
LINE_PX = 300        # text box is 308px; keep a margin
MAX_LINES = 3

warnings = []


def warn(msg):
    warnings.append(msg)


# ---------------------------------------------------------------- text encoding
SUBST = {'—': '―', '–': '-', '~': '～', '‘': "'", '’': "'", '“': '"', '”': '"', '♥': '♡'}


def smart_quotes(s):
    # the font's … is a Japanese mid-height ellipsis; use baseline periods
    s = s.replace('…', '...').replace('--', '―')
    out = []
    dq = False
    for i, ch in enumerate(s):
        ch = SUBST.get(ch, ch)
        if ch == '"':
            # opening if at start or after space/opening bracket, else closing
            prev = s[i - 1] if i else ' '
            opening = prev in ' (|[' or (not dq and prev not in '.,!?…―-')
            out.append('“' if opening else '”')
            dq = opening
        elif ch == "'":
            out.append('’')
        else:
            out.append(ch)
    return ''.join(out)


def to_fullwidth(s):
    o = []
    for ch in s:
        c = ord(ch)
        if ch == ' ':
            o.append('　')
        elif 0x21 <= c <= 0x7e:
            o.append(chr(c + 0xFEE0))
        else:
            o.append(ch)
    return ''.join(o)


def encode_line(s):
    s = extrachars.apply_text(s)   # accented letters etc. -> carrier kanji (see tools/lib/extrachars.py)
    try:
        return to_fullwidth(s).encode('cp932')
    except UnicodeEncodeError as e:
        warn(f'unencodable character in {s!r}: {e}')
        return to_fullwidth(s).encode('cp932', 'replace')


def all_translated_text():
    """Every string that ends up in Shift-JIS or next to it (used to plan extra characters)."""
    for t in TR.rglob('*.txt'):
        for ln in t.read_text(encoding='utf-8').splitlines():
            if ln[:1].isdigit() and '\t' in ln:
                yield smart_quotes(ln.split('\t', 1)[1])
    cs = TR / 'code_strings.tsv'
    if cs.exists():
        for ln in cs.read_text(encoding='utf-8').splitlines():
            f = ln.split('\t')
            if len(f) >= 3 and ln.startswith('0x'):
                yield f[2]


def encode_page(lines):
    return b'br'.join(encode_line(l) for l in lines)


# ---------------------------------------------------------------- metrics
class Metrics:
    def __init__(self, font_bytes):
        self.f = Font(font_bytes)
        self.cache = {}

    def w(self, ch):
        if ch not in self.cache:
            fw = to_fullwidth(ch)
            self.cache[ch] = self.f.width(fw)[2]
        return self.cache[ch]

    def width(self, s):
        return sum(self.w(c) for c in s)


def wrap_words(words, m):
    """Greedy wrap a list of words into lines no wider than LINE_PX."""
    lines, cur = [], ''
    for w in words:
        cand = w if not cur else cur + ' ' + w
        if m.width(cand) <= LINE_PX:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = w
            if m.width(w) > LINE_PX:
                warn(f'word wider than a line: {w!r}')
    if cur:
        lines.append(cur)
    return lines


def page_ok(lines):
    return len(lines) <= MAX_LINES and sum(len(l) for l in lines) + len(lines) - 1 <= PAGE_UNITS


def break_cost(word):
    w = word.rstrip('”’")')
    if w.endswith(('.', '!', '?', '…')):
        return 0
    if w.endswith((',', ';', ':', '―', '-')):
        return 4
    return 12


def paginate(text, m):
    """Split text into pages (list of list of lines) minimising page count, then awkward breaks."""
    pages = []
    for chunk in text.split('|'):
        words = chunk.split()
        if not words:
            continue
        n = len(words)
        INF = float('inf')
        best = [(INF, None)] * (n + 1)
        best[0] = (0, None)
        for j in range(1, n + 1):
            for i in range(j - 1, -1, -1):
                lines = wrap_words(words[i:j], m)
                if not page_ok(lines):
                    if i < j - 1:
                        break
                    lines = lines  # single overlong word: accept, warned
                if best[i][0] == INF:
                    continue
                units = sum(len(l) for l in lines)
                cost = best[i][0] + 1000 + (break_cost(words[j - 1]) if j < n else 0) + (40 - units if units < 40 else 0) * 0.3
                if cost < best[j][0]:
                    best[j] = (cost, i)
        idx = []
        j = n
        while j:
            i = best[j][1]
            idx.append((i, j))
            j = i
        for i, j in reversed(idx):
            pages.append(wrap_words(words[i:j], m))
    return pages


# ---------------------------------------------------------------- translations
def load_tr(path):
    tr = {}
    if not path.exists():
        return tr
    for ln, raw in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        if not raw.strip() or raw.startswith('#'):
            continue
        num, sep, text = raw.partition('\t')
        if not sep or not num.strip().isdigit():
            warn(f'{path.relative_to(ROOT)}:{ln}: bad line {raw!r}')
            continue
        tr[int(num)] = text.strip()
    return tr


def atoi(s):
    m = re.match(r'\s*(-?\d+)', s)
    return int(m.group(1)) if m else 0


def choice_lines(cmd_bytes):
    ch = set()
    for raw in cmd_bytes.split(b'\r\n'):
        l = raw.decode('cp932', 'replace').strip()
        if l.startswith('selection'):
            parts = [x.strip() for x in l.split(' ', 1)[1].split(',')]
            for i in range(atoi(parts[0])):
                ch.add(atoi(parts[1 + 2 * i]))
    return ch


# Bugs in the original command scripts (see docs/CUT_CONTENT.md, "Bugs"). Each old text must occur
# exactly once in the file; lines are joined with \n here and converted to the file's \r\n.
SCRIPT_FIXES = {
    # Kotonoha kisses Makoto here, but "kissed Kotonoha" (fl576) was never set, so the follow-up
    # scene in ev_kt004 (branch 02, fully voiced) and Karen's kiss check in ev_kr003 never trigger.
    '01SK/ev_sk006.txt': [(
        '; ギャラリーアンロック\nvar sf125 = 1\n',
        '; ギャラリーアンロック\nvar sf125 = 1\n\n; フラグ　言葉とキス（修正）\nvar fl576 = 1\n')],
    # The "kissed Kokoro" check tested fl591 (set by an unrelated Karen talk in ev_kr000);
    # Kokoro's kiss flag is fl581 (ev_kk003).
    '07KR/ev_kr003.txt': [
        ('; ※心とキス\nif fl591 = 1\n', '; ※心とキス\nif fl581 = 1\n'),
        # typo: kr_08147 does not exist, the recording is kr_0814 ("...Yes.")
        ('playvoice kr_08147\n', 'playvoice kr_0814\n')],
    # The hot spring flag was set after the jump that ends the branch, so it never ran and the
    # shared hot spring event (ev_al021) could still trigger afterwards.
    '05OT/ev_ot006.txt': [
        ('jump ev_ot006_06\n\n; フラグ　温泉\nvar fl421 = 1\n',
         'var fl421 = 1\n\njump ev_ot006_06\n\n; フラグ　温泉（修正：ジャンプの前へ移動）\n')],
    # Kotonoha's lines in her Showdown ending call cues that don't exist (silent);
    # the recordings are in the voice bank as ed_0002/0020/0028.
    '02KT/ev_kt005.txt': [
        ('playvoice kt_0002\n', 'playvoice ed_0002\n'),
        ('playvoice kt_0020\n', 'playvoice ed_0020\n'),
        ('playvoice kt_0028\n', 'playvoice ed_0028\n')],
}


def fix_script(rel, cmd):
    fixes = SCRIPT_FIXES.get(rel.as_posix())
    if not fixes:
        return cmd
    s = cmd.decode('cp932').replace('\r\n', '\n')
    for old, new in fixes:
        if s.count(old) != 1:
            warn(f'{rel}: script fix not applied ({s.count(old)} matches): {old[:40]!r}')
            continue
        s = s.replace(old, new)
    return s.replace('\n', '\r\n').encode('cp932')


def build_script(rel, m, stats):
    jsrc = (SRC / 'script_j' / rel).read_bytes().split(b'\r\n')
    cpath = SRC / 'script' / rel
    cmd = fix_script(rel, cpath.read_bytes()) if cpath.exists() else b''
    choices = choice_lines(cmd)
    tr = load_tr((TR / 'script' / rel).with_suffix('.txt'))
    out_lines = []
    newnum = {}
    for i, raw in enumerate(jsrc, 1):
        if i in tr and raw and not raw.startswith(b';'):
            text = smart_quotes(tr[i])
            if i in choices:
                if len(text) > CHOICE_CHARS or m.width(text) > LINE_PX:
                    warn(f'{rel}:{i}: choice too long ({len(text)} > {CHOICE_CHARS}): {text!r}')
                pages = [[text[:CHOICE_CHARS]]]
            else:
                pages = paginate(text, m)
            stats['tr'] += 1
            stats['pages'] += len(pages)
            nums = []
            for p in pages:
                if not page_ok(p):
                    warn(f'{rel}:{i}: page exceeds limits: {p!r}')
                out_lines.append(encode_page(p))
                nums.append(len(out_lines))
            newnum[i] = nums
        else:
            if raw and not raw.startswith(b';'):
                stats['untr'] += 1
            out_lines.append(raw)
            newnum[i] = [len(out_lines)]
    # rewrite command script
    new_cmd = []
    for raw in cmd.split(b'\r\n'):
        l = raw.decode('cp932')
        body = l.strip()
        indent = l[:len(l) - len(l.lstrip())]
        if body.startswith('settext '):
            n = atoi(body[8:])
            nums = newnum.get(n, [n])
            seq = []
            for k, x in enumerate(nums):
                if k:
                    seq.append(indent + 'bwait')
                seq.append(f'{indent}settext {x}')
            new_cmd.extend(seq)
        elif body.startswith('selection '):
            parts = [x.strip() for x in body[10:].split(',')]
            for k in range(atoi(parts[0])):
                parts[1 + 2 * k] = str(newnum.get(atoi(parts[1 + 2 * k]), [atoi(parts[1 + 2 * k])])[0])
            new_cmd.append(f'{indent}selection ' + ','.join(parts))
        else:
            new_cmd.append(l)
    return b'\r\n'.join(out_lines), '\r\n'.join(new_cmd).encode('cp932')


def build_names(m):
    src = (SRC / 'script_j' / 'namelist.txt').read_bytes().split(b'\r\n')
    tr = load_tr(TR / 'names.txt')
    out = []
    for i, raw in enumerate(src, 1):
        if i in tr:
            if len(tr[i]) > NAME_CHARS:
                warn(f'name too long: {tr[i]!r}')
            out.append(encode_line(tr[i]))
        else:
            out.append(raw)
    return b'\r\n'.join(out)


# ---------------------------------------------------------------- layouts
def build_common():
    d = (WORK / 'base' / 'romfs' / 'Layout' / 'common.arc').read_bytes()
    f = {n: b for n, b, o in read_darc(d)[1]}
    font = patch_font(f['font/sample.bcfnt'])
    extrachars.plan(Font(font), all_translated_text(), warn)
    font = extrachars.patch_font_cmap(font)
    rep = {
        'font/sample.bcfnt': font,
        'blyt/name_text.bclyt': set_pane(set_bufsize(f['blyt/name_text.bclyt'], {'TextBox_00': 40}), 'TextBox_00', width=98, tx=15.3),
        # backlog name boxes: widen to the right only (pane is centred at x=-157; keep the left edge at -192)
        'blyt/log_text.bclyt': set_pane(set_pane(set_pane(set_pane(
            set_bufsize(f['blyt/log_text.bclyt'], {f'TextBox_0{i}': 40 for i in range(4)}),
            'TextBox_00', width=98, tx=-143.0), 'TextBox_01', width=98, tx=-143.0),
            'TextBox_02', width=98, tx=-143.0), 'TextBox_03', width=98, tx=-143.0),
        'blyt/story_sentaku_text.bclyt': set_bufsize(f['blyt/story_sentaku_text.bclyt'], {f'TextBox_0{i}': 120 for i in range(1, 5)}),
        # save slot: show "Day 01" instead of "01日目" (the day label image moves in front)
        'blyt/save_load_text.bclyt': set_pane(f['blyt/save_load_text.bclyt'], 'TextBox_01', tx=44.0),
        # text buffers sized for short Japanese strings (bytes incl. terminator)
        'blyt/dialog_text.bclyt': set_bufsize(f['blyt/dialog_text.bclyt'], {'TextBox_00': 200}),
        'blyt/omake_text.bclyt': set_bufsize(f['blyt/omake_text.bclyt'],
                                             {**{f'TextBox_0{i}': 60 for i in range(5)},
                                              **{f'TextBox_{i}': 120 for i in range(10, 20)}}),
        'blyt/battle_low_text_2.bclyt': set_bufsize(f['blyt/battle_low_text_2.bclyt'],
                                                    {'TextBox_03': 40, 'TextBox_12': 40, 'TextBox_13': 40, 'TextBox_16': 200}),
        'blyt/info_text.bclyt': set_bufsize(f['blyt/info_text.bclyt'],
                                            {**{f'TextBox_0{i}': 40 for i in range(4, 10)}, 'TextBox_10': 200, 'TextBox_26': 40}),
    }
    return rebuild(d, rep), font


# pane edits for other archives: {arc: {layout file: [(pane, set_pane kwargs)]}}
LAYOUT_EDITS = {
    'save_load': {'blyt/save_load.bclyt': [('s_day_00', dict(tx=17.0))]},
}


def build_layouts(romfs):
    """Re-encode translated textures (translation/images) and apply pane edits; returns arcs written."""
    img_root = TR / 'images'
    arcs = {p.name for p in img_root.iterdir() if p.is_dir()} if img_root.exists() else set()
    arcs |= set(LAYOUT_EDITS)
    arcs.discard('common')
    for arc in sorted(arcs):
        src = WORK / 'patch' / 'romfs' / 'Layout' / f'{arc}.arc'
        if not src.exists():
            src = WORK / 'base' / 'romfs' / 'Layout' / f'{arc}.arc'
        data = src.read_bytes()
        files = {n: b for n, b, o in read_darc(data)[1]}
        rep = {}
        for png in sorted((img_root / arc).glob('*.png')) if (img_root / arc).exists() else []:
            key = f'timg/{png.stem}.bclim'
            if key not in files:
                warn(f'image {arc}/{png.name}: no such texture')
                continue
            try:
                rep[key] = bclim_encode(Image.open(png), files[key])
            except NotImplementedError as e:
                warn(f'image {arc}/{png.name}: unsupported texture format {e}')
        for lyt, edits in LAYOUT_EDITS.get(arc, {}).items():
            d = files[lyt]
            for pane, kw in edits:
                d = set_pane(d, pane, **kw)
            rep[lyt] = d
        (romfs / 'Layout' / f'{arc}.arc').write_bytes(rebuild(data, rep))
    return arcs


# ---------------------------------------------------------------- code patch
def make_ips(orig, new):
    out = bytearray(b'PATCH')
    i, n = 0, len(new)
    while i < n:
        if i < len(orig) and orig[i] == new[i]:
            i += 1
            continue
        j = i
        while j < n and j - i < 0xFFFF and not (j < len(orig) and orig[j:j + 8] == new[j:j + 8]):
            j += 1
        if i == 0x454F46:  # 'EOF' offset is reserved
            i -= 1
        out += struct.pack('>I', i)[1:] + struct.pack('>H', j - i) + new[i:j]
        i = j
    out += b'EOF'
    return bytes(out)


def build_code():
    code = bytearray((WORK / 'patch' / 'code.bin').read_bytes())
    orig = bytes(code)
    # send the update's patch:/ lookups to rom:/ so LayeredFS serves every file
    for path in ('Script/script/%s/%s.txt', 'Script/script_j/%s/%s.txt', 'Layout/%s.arc', 'Layout/cg%03d.arc'):
        old = ('patch:/' + path).encode('utf-16le') + b'\0\0'
        new = ('rom:/' + path).encode('utf-16le') + b'\0\0'
        new = new + b'\0' * (len(old) - len(new))
        k = code.find(old)
        if k < 0:
            warn(f'code: path {path} not found')
            continue
        code[k:k + len(old)] = new
    # With every patch:/ path redirected, the update archive is never read. Skip mounting it:
    # emulators that layer mods onto the update RomFS (Azahar) fail to open it, which the game
    # treats as fatal. Replace `bl MountPatch` with `mov r0,#0` (success).
    sig = bytes.fromhex('2c008fe2' '00408de5')  # add r0,pc,#44 ("patch:") ; str r4,[sp]
    k = code.find(sig)
    if k < 0 or code.find(sig, k + 1) >= 0 or code[k + 11] != 0xEB:
        warn('code: MountPatch call not found uniquely')
    else:
        code[k + 8:k + 12] = bytes.fromhex('0000a0e3')  # mov r0,#0
    # The script object holds name[0xE50, 6 units] followed directly by choices[0xE5C + 46*i] and
    # jump labels[0xF14 + 30*i]. English names (>5 chars) lose their terminator when choice 1 is
    # written, and the name plate then shows "Makoto<choice text>". Shift choices and labels 8 bytes
    # later (labels are <= 12 chars, so slot 4 still ends before the next field at 0xF8C).
    for va, old, new in (
        (0x217198, 'e2822f97', 'e2822f99'),  # choice write: add r2,r2,#604 -> #612
        (0x217294, 'e2822f97', 'e2822f99'),  # choice read (2-choice layout)
        (0x217454, 'e2822f97', 'e2822f99'),  # choice read
        (0x2171e0, 'e5c08f14', 'e5c08f1c'),  # label write: strb r8,[r0,#0xf14] -> #0xf1c
        (0x2171e4, 'e2833015', 'e283301d'),  # label chars: add r3,r3,#21 -> #29
        (0x21926c, 'e2811fc5', 'e2811fc7'),  # label read: add r1,r1,#788 -> #796
        # Backlog redraw (fn 0x18bd44) copies each speaker name (Shift-JIS) into a 12-byte stack
        # buffer at sp+160, right below the saved registers. Full-width "Makoto" (12 bytes + NUL)
        # overwrote saved r4 and the backlog could no longer be closed. Grow the frame by 32 bytes.
        (0x18bd48, 'e24dd0ac', 'e24dd0cc'),  # sub sp,sp,#172 -> #204
        (0x18bec4, 'e28dd0ac', 'e28dd0cc'),  # add sp,sp,#172 -> #204 (epilogue 1)
        (0x18c00c, 'e28dd0ac', 'e28dd0cc'),  # add sp,sp,#172 -> #204 (epilogue 2)
    ):
        o = va - 0x100000
        if code[o:o + 4] != bytes.fromhex(old)[::-1]:
            warn(f'code: unexpected instruction at {va:#x}')
            continue
        code[o:o + 4] = bytes.fromhex(new)[::-1]
    import codepatch
    codepatch.apply(code, TR, warn)
    return make_ips(orig, bytes(code))


# ---------------------------------------------------------------- main
def ensure_images():
    """translation/images/ is generated from the game's own textures, so it is not in git:
    (re)run tools/imagegen.py when it is missing or older than translation/images.py."""
    out, jobs = TR / 'images', TR / 'images.py'
    pngs = list(out.rglob('*.png')) if out.exists() else []
    if jobs.exists() and (not pngs or max(p.stat().st_mtime for p in pngs) < jobs.stat().st_mtime):
        print('generating translated textures (tools/imagegen.py)...')
        import subprocess
        subprocess.run([sys.executable, str(ROOT / 'tools' / 'imagegen.py')], check=True)


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    romfs = OUT / 'romfs'
    common, font = build_common()
    m = Metrics(font)
    (romfs / 'Layout').mkdir(parents=True)
    (romfs / 'Layout' / 'common.arc').write_bytes(common)
    # files only present in the update must also be reachable through rom:/
    for f in (WORK / 'patch' / 'romfs' / 'Layout').glob('*.arc'):
        shutil.copy(f, romfs / 'Layout' / f.name)
    ensure_images()
    build_layouts(romfs)
    stats = {'tr': 0, 'untr': 0, 'pages': 0}
    per_file = []
    for tf in sorted((SRC / 'script_j').rglob('*.txt')):
        rel = tf.relative_to(SRC / 'script_j')
        if rel.name == 'namelist.txt':
            continue
        before = dict(stats)
        j, c = build_script(rel, m, stats)
        for sub, data in (('script_j', j), ('script', c)):
            if sub == 'script' and not (SRC / 'script' / rel).exists():
                continue
            p = romfs / 'Script' / sub / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
        per_file.append((str(rel), stats['tr'] - before['tr'], stats['untr'] - before['untr']))
    (romfs / 'Script' / 'script_j' / 'namelist.txt').write_bytes(build_names(m))
    (OUT / 'code.ips').write_bytes(build_code())
    rep = [f"translated lines: {stats['tr']}  untranslated: {stats['untr']}  pages: {stats['pages']}"]
    rep += [f'{r}\t{t}\t{u}' for r, t, u in per_file if t]
    rep += ['', f'{len(warnings)} warnings:'] + warnings
    (OUT / 'report.txt').write_text('\n'.join(rep) + '\n', encoding='utf-8')
    print(rep[0])
    print(f'{len(warnings)} warnings (see build/report.txt)')
    for w in warnings[:15]:
        print('  ', w)
    if '--strict' in sys.argv and warnings:
        sys.exit(1)


if __name__ == '__main__':
    main()
