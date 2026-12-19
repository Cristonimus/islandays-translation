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
from bclyt import set_bufsize, set_pane, clone_text_pane, set_text_style
from bclim import encode as bclim_encode
from PIL import Image

WORK = ROOT / 'work'
SRC = WORK / 'src' / 'Script'
TR = ROOT / 'translation'
OUT = ROOT / 'build'

# ---- engine limits (see docs/TRANSLATING.md) ----
PAGE_UNITS = 200     # max characters per page, each line break counts as 1 (buffers hold 255; see PAGE_PATCHES)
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


def load_restore():
    """translation/restore.py: restored cut content (behind the New Game switch)."""
    import importlib.util
    path = TR / 'restore.py'
    spec = importlib.util.spec_from_file_location('restore', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.FLAG, mod.SCRIPTS


FLAG, RESTORE = load_restore() if (TR / 'restore.py').exists() else ('', {})


def restore_script(rel, jsrc, cmd):
    """Append restored lines to the text file, fill in their numbers and patch the command script.
    Returns (jsrc, cmd, {line number: English})."""
    # whole new event scripts: translation/restore/<path>.cmd (UTF-8) + <path>.tsv (n, Japanese, English)
    base = TR / 'restore' / rel.with_suffix('')
    if base.with_suffix('.cmd').exists():
        rows = {}
        for ln in base.with_suffix('.tsv').read_text(encoding='utf-8').splitlines():
            if ln.strip() and not ln.startswith('#'):
                f = ln.split('\t')
                rows[int(f[0])] = (f[1], f[2] if len(f) > 2 else '')
        jsrc = [rows.get(i, ('', ''))[0].encode('cp932') for i in range(1, max(rows) + 1)] + [b'']
        english = {i: en for i, (jp, en) in rows.items() if en}
        cmd = base.with_suffix('.cmd').read_text(encoding='utf-8').replace('\n', '\r\n').encode('cp932')
        return jsrc, cmd, english
    r = RESTORE.get(rel.as_posix())
    if not r:
        return jsrc, cmd, {}
    jsrc = list(jsrc)
    trailing = bool(jsrc) and jsrc[-1] == b''
    if trailing:
        jsrc.pop()
    nums, english = {}, {}
    for name, (jp, en) in r.get('lines', {}).items():
        jsrc.append(jp.encode('cp932'))
        nums[name] = len(jsrc)
        english[len(jsrc)] = en
    if trailing:
        jsrc.append(b'')
    s = cmd.decode('cp932').replace('\r\n', '\n')
    # re-enable lines the developers commented out ("※セリフ削除"), behind the switch
    for item in r.get('uncomment', []):
        n, novoice = (item, False) if isinstance(item, int) else (item[0], item[1] == 'novoice')
        lines = s.split('\n')
        hits = [k for k, l in enumerate(lines) if re.fullmatch(rf';\s*settext {n}\s*', l)]
        if len(hits) != 1:
            warn(f'{rel}: restore uncomment {n}: {len(hits)} commented settext lines')
            continue
        k = hits[0]
        a = k
        while a > 0 and re.fullmatch(r';\s*(setname|playvoice|setchr) .*', lines[a - 1]):
            a -= 1
        b = k + 1 if k + 1 < len(lines) and re.fullmatch(r';\s*bwait\s*', lines[k + 1]) else k
        body = [l.lstrip('; ').strip() for l in lines[a:b + 1]]
        if novoice:
            body = [l for l in body if not l.startswith('playvoice')]
        if not any(l.startswith('bwait') for l in body):
            body.append('bwait')
        block = [f'; ★復元：削除されたセリフ {n}', f'if {FLAG} = 1'] + ['\t' + l for l in body] + ['endif']
        lines[b + 1:b + 1] = block
        s = '\n'.join(lines)
    for old, new in r.get('patches', []):
        if s.count(old) != 1:
            warn(f'{rel}: restore patch not applied ({s.count(old)} matches): {old[:40]!r}')
            continue
        new = re.sub(r'\{(\w+)\}', lambda mm: str(nums[mm.group(1)]) if mm.group(1) in nums else mm.group(0), new)
        s = s.replace(old, new)
    left = re.findall(r'\{\w+\}', s)
    if left:
        warn(f'{rel}: unresolved restore placeholders {left}')
    return jsrc, s.replace('\n', '\r\n').encode('cp932'), english


def build_script(rel, m, stats):
    jsrc = (SRC / 'script_j' / rel).read_bytes().split(b'\r\n')
    cpath = SRC / 'script' / rel
    cmd = fix_script(rel, cpath.read_bytes()) if cpath.exists() else b''
    jsrc, cmd, restored = restore_script(rel, jsrc, cmd)
    choices = choice_lines(cmd)
    tr = load_tr((TR / 'script' / rel).with_suffix('.txt'))
    tr.update(restored)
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
            set_bufsize(f['blyt/log_text.bclyt'], {**{f'TextBox_0{i}': 40 for i in range(4)},
                                                   **{f'TextBox_0{i}': 512 for i in range(4, 8)}}),
            'TextBox_00', width=98, tx=-143.0), 'TextBox_01', width=98, tx=-143.0),
            'TextBox_02', width=98, tx=-143.0), 'TextBox_03', width=98, tx=-143.0),
        'blyt/story_sentaku_text.bclyt': set_bufsize(f['blyt/story_sentaku_text.bclyt'], {f'TextBox_0{i}': 120 for i in range(1, 5)}),
        # save slot: show "Day 01" instead of "01日目" (the day label image moves in front)
        'blyt/save_load_text.bclyt': save_load_text(f['blyt/save_load_text.bclyt']),
        # text buffers sized for short Japanese strings (bytes incl. terminator)
        'blyt/dialog_text.bclyt': set_bufsize(f['blyt/dialog_text.bclyt'], {'TextBox_00': 200}),
        'blyt/window_text.bclyt': set_bufsize(f['blyt/window_text.bclyt'], {'TextBox_00': 512}),  # message window
        'blyt/omake_text.bclyt': set_bufsize(f['blyt/omake_text.bclyt'],
                                             {**{f'TextBox_0{i}': 60 for i in range(5)},
                                              **{f'TextBox_{i}': 120 for i in range(10, 20)}}),
        'blyt/battle_low_text_2.bclyt': set_bufsize(f['blyt/battle_low_text_2.bclyt'],
                                                    {'TextBox_03': 40, 'TextBox_12': 40, 'TextBox_13': 40, 'TextBox_16': 200}),
        # info screen; TextBox_31/32 are the weapon page's traits ("Anti-air"): 2 characters wide in
        # Japanese, so wider to the right (left edge kept at 74.45) and a bigger buffer
        'blyt/info_text.bclyt': set_pane(set_pane(set_bufsize(f['blyt/info_text.bclyt'],
                                            {**{f'TextBox_0{i}': 40 for i in range(4, 10)}, 'TextBox_10': 200, 'TextBox_26': 40,
                                             'TextBox_31': 40, 'TextBox_32': 40}),
                                            'TextBox_31', width=80.0, tx=114.45), 'TextBox_32', width=80.0, tx=114.45),
    }
    return rebuild(d, rep), font


MARKER_COLOR = (110, 240, 200, 255)   # mint, like the LOAD/SAVE title bar


def save_load_text(d):
    """Save slot box text. "Day 01" instead of "01日目" (the day label image moves in front), plus a
    fourth line, TextBox_04, where the slot marker patch writes "Cut content ON"."""
    d = set_pane(d, 'TextBox_01', tx=44.0)
    d = clone_text_pane(d, 'TextBox_03', 'TextBox_04')
    d = set_bufsize(d, {'TextBox_04': 40})
    d = set_pane(d, 'TextBox_04', width=124.0, tx=0.0, ty=-39.0)
    return set_text_style(d, 'TextBox_04', color=MARKER_COLOR, position=4, font_size=(12.0, 15.5))


# pane edits for other archives: {arc: {layout file: [(pane, set_pane kwargs)]}}
LAYOUT_EDITS = {
    # the slot box grows 16 px downwards to make room for the marker line
    'save_load': {'blyt/save_load.bclyt': [('s_day_00', dict(tx=17.0)),
                                           ('saveload_frame_0', dict(height=80.0, ty=-9.0))]},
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


def build_code(cia=False):
    """The patched v1.1 executable: an IPS patch for LayeredFS (Luma3DS, emulator mods), or with
    cia=True the whole patched code for tools/cia.py, which reads the mod from its own update RomFS."""
    code = bytearray((WORK / 'patch' / 'code.bin').read_bytes())
    orig = bytes(code)
    # LayeredFS: send the update's patch:/ lookups to rom:/ so LayeredFS serves every file
    for path in () if cia else ('Script/script/%s/%s.txt', 'Script/script_j/%s/%s.txt', 'Layout/%s.arc', 'Layout/cg%03d.arc'):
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
    if cia:
        # The CIA is an update: the game mounts it as patch:, with a 32 KB work buffer that also caches
        # the RomFS directory and file tables. The official update's tables fit; the mod's 598 files
        # don't, and the mount fails (fatal error at boot). Mount it without the table cache.
        o = 0x104b84 - 0x100000
        if code[o:o + 4] != bytes.fromhex('0100a0e3'):
            warn('code: unexpected MountPatch cache argument')
        else:
            code[o:o + 4] = bytes.fromhex('0000a0e3')   # mov r0,#1 -> #0 (useCache = false)
    elif k < 0 or code.find(sig, k + 1) >= 0 or code[k + 11] != 0xEB:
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
        # overwrote saved r4 and the backlog could no longer be closed. The frame grows from 172 to
        # 716 bytes: sp+160..204 for the name, and sp+204..716 for the page text (see PAGE_PATCHES).
        (0x18bd48, 'e24dd0ac', 'e24ddfb3'),  # sub sp,sp,#172 -> #716
        (0x18bec4, 'e28dd0ac', 'e28ddfb3'),  # add sp,sp,#172 -> #716 (epilogue 1)
        (0x18c00c, 'e28dd0ac', 'e28ddfb3'),  # add sp,sp,#172 -> #716 (epilogue 2)
    ) + PAGE_PATCHES:
        o = va - 0x100000
        if code[o:o + 4] != bytes.fromhex(old)[::-1]:
            warn(f'code: unexpected instruction at {va:#x}')
            continue
        code[o:o + 4] = bytes.fromhex(new)[::-1]
    o = TYPEWRITER_AT - 0x100000
    if code[o:o + 4] != bytes.fromhex('010082e2'):  # add r0,r2,#1
        warn('code: unexpected typewriter copy loop')
    else:
        block = TYPEWRITER + bytes.fromhex('00f020e3') * ((TYPEWRITER_LEN - len(TYPEWRITER)) // 4)
        code[o:o + TYPEWRITER_LEN] = block
        code[o + 0x50:o + 0x54] = arm_bl(TYPEWRITER_AT + 0x50, SET_PANE_TEXT)
        code[o + 0x6c:o + 0x70] = struct.pack('<I', 0xEA000000 | (((0x18c15c - (TYPEWRITER_AT + 0x6c + 8)) >> 2) & 0xFFFFFF))
    import codepatch
    at = codepatch.apply(code, TR, warn, reserve_code=len(SLOT_MARKER) + (len(OPEN_HOOK) if cia else 0))
    slot_marker(code, at)
    if cia:
        open_hook(code, at + len(SLOT_MARKER))
    restore_events(code)
    return bytes(code) if cia else make_ips(orig, bytes(code))


# ---- longer text pages ----
# The engine was built for short Japanese pages. A page goes through four buffers, all about 138-140
# bytes (68 characters), and nothing checks the length:
#  1. the page loader (fn 0x18d304) copies the Shift-JIS line into a 140-byte stack buffer;
#  2. it converts it to UTF-16 into a buffer inside the script object at +0xDC6, which ends where
#     the speaker name (+0xE50) begins;
#  3. the typewriter (fn 0x18c094) copies the visible part into a 196-byte stack buffer;
#  4. the backlog (fn 0x18bd44) converts each page again into a 144-byte stack buffer.
# The stack buffers get bigger frames. The object buffer moves to PAGE_BUF, free memory after .bss
# (.bss ends at 0x314a74; the startup code clears up to there, and the rest of the page is unused).
# The text panes (window_text, log_text) get bigger buffers in build_common().
PAGE_BUF = 0x314b00          # 512 bytes, up to 0x314d00; built as mov #0x310000 + orr #0x4b00
PAGE_PATCHES = (
    (0x18d314, 'e24dd08c', 'e24ddc02'),  # 1. loader: sub sp,sp,#140 -> #512
    (0x18d420, 'e28dd08c', 'e28ddc02'),  #    add sp,sp,#140 -> #512
    (0x18c0a4, 'e24dd0c4', 'e24ddc02'),  # 3. typewriter: sub sp,sp,#196 -> #512
    (0x18c160, 'e28dd0c4', 'e28ddc02'),  #    add sp,sp,#196 -> #512
    (0x18be84, 'e1a0200d', 'e28d20cc'),  # 4. backlog: page text at sp+204, not sp (loader dst)
    (0x18be98, 'e1a0200d', 'e28d20cc'),  #    ... and the text given to the pane
    (0x18bfcc, 'e1a0200d', 'e28d20cc'),
    (0x18bfe0, 'e1a0200d', 'e28d20cc'),
    # 2. object+0xDC6 -> PAGE_BUF
    (0x18c144, 'e2852c0d', 'e3a02831'),  # typewriter, show whole page: add r2,r5,#3328 -> mov r2,#0x310000
    (0x18c14c, 'e28220c6', 'e3822c4b'),  #                             add r2,r2,#198 -> orr r2,r2,#0x4b00
    (0x18e640, 'e2852c0d', 'e3a02831'),  # redraw after the menu
    (0x18e648, 'e28220c6', 'e3822c4b'),
    (0x2167c4, 'e2842c0d', 'e3a02831'),  # settext: loader destination (kept in r9)
    (0x2167cc, 'e28220c6', 'e3822c4b'),
    (0x2167f4, 'e19110b4', 'e1d110b0'),  # settext: ldrh r1,[r1,r4] -> ldrh r1,[r1] (literal = PAGE_BUF)
    (0x216810, 'e0841080', 'e0891080'),  # settext, counting characters for auto mode: base r4+0xDC6 -> r9
    (0x216814, 'e2811c0d', 'e320f000'),
    (0x21681c, 'e1d11cb6', 'e1d110b0'),
    (0x21682c, 'e0841080', 'e0891080'),
    (0x216830, 'e2811c0d', 'e320f000'),
    (0x216838, 'e1d11cb6', 'e1d110b0'),
    (0x21686c, 'e2842c0d', 'e3a02831'),  # textclear
    (0x216870, 'e28220c6', 'e3822c4b'),
    (0x216874, 'e18050b4', 'e1c050b0'),  # textclear: strh r5,[r0,r4] -> strh r5,[r0]
    (0x216954, '00000dc6', '00314b00'),  # literal: offset 0xDC6 -> PAGE_BUF
    (0x2195c8, 'e18030b4', 'e1c030b0'),  # script init: strh r3,[r0,r4] -> strh r3,[r0]
    (0x219780, '00000dc6', '00314b00'),  # literal
)
# 3. the typewriter's copy loop read obj+0xDC4 with pre-indexed loads; rewritten to copy from PAGE_BUF
# (0x18c184-0x18c20c, same registers and results; bl/b offsets are filled in by build_code)
TYPEWRITER_AT, TYPEWRITER_LEN = 0x18c184, 0x8c
TYPEWRITER = bytes.fromhex(
    '010082e2' '000050e3' '0dc0a0e1' '0060a0e3' 'b40084e5' '080000da'   # r0 = n; r12 = sp; r6 = 0; if n<=0 skip
    '3118a0e3' '4b1c81e3' '0020a0e3'                                    # r1 = PAGE_BUF; r2 = 0
    'b26091e1' 'b2608ce1' '022082e2' '800052e1' 'faffffba'              # copy n halfwords to sp
    'b46094e5'                                                          # r6 = n
    '0c20a0e1' '50108fe2' '86008ce0' 'b030c0e1' 'b40095e5' '000000eb'   # cut at n, set pane text (bl)
    '3108a0e3' '4b0c80e3' '860080e0' 'b000d0e1' '000050e3' 'b4708405'   # if PAGE_BUF[n] == 0: done
    '000000ea')                                                         # b 0x18c15c


# Slot marker: the save/load slot box shows "Cut content ON" for saves made with the restored-content
# switch (fl900) on. The three slot box routines (0x18a338, 0x18a7f8, 0x1964ec; one per save/load
# screen) all test whether the slot holds data with `ldrb r0,[slot+0x40a]; cmp r0,#0`. That cmp
# becomes a call to the stub below, which writes the marker (or an empty string) into TextBox_04 and
# then redoes the cmp. At the hook r1 = save base G, r4 = menu object ([r4+0x280] slot, [r4+0xa0]
# text layout). fl900 is bit 4 of byte G + slot*0xC0 + 0x47C (flag bits start at slot+0x38, LSB first).
# Assembled with llvm-mc (armv6k); the bl at +0x30 is filled in by slot_marker().
SLOT_MARKER = bytes.fromhex(
    '0f502de9'  # push  {r0-r3, r12, lr}
    '803294e5'  # ldr   r3, [r4, #0x280]      slot
    '833083e0'  # add   r3, r3, r3, lsl #1
    '033381e0'  # add   r3, r1, r3, lsl #6    G + slot*0xC0
    '7c34d3e5'  # ldrb  r3, [r3, #0x47c]      flags fl896-fl903
    '30208fe2'  # adr   r2, s_empty
    '000050e3'  # cmp   r0, #0                empty slot: clear the line
    '0100000a'  # beq   1f
    '100013e3'  # tst   r3, #0x10             fl900
    '22208f12'  # adrne r2, s_label
    'a00094e5'  # 1: ldr r0, [r4, #0xa0]
    '0c108fe2'  # adr   r1, s_pane
    'feffffeb'  # bl    0x195da8              set pane text (null-safe)
    '0f50bde8'  # pop   {r0-r3, r12, lr}
    '000050e3'  # cmp   r0, #0                the instruction we replaced
    '1eff2fe1'  # bx    lr
) + b'TextBox_04\0\0' + b'\0\0' + 'Cut content ON'.encode('utf-16le') + b'\0\0'
SLOT_MARKER_HOOKS = (0x18a37c, 0x18a83c, 0x196530)
SET_PANE_TEXT = 0x195da8


def arm_bl(src, dst):
    return struct.pack('<I', 0xEB000000 | (((dst - (src + 8)) >> 2) & 0xFFFFFF))


def slot_marker(code, at):
    va = 0x100000 + at
    for h in SLOT_MARKER_HOOKS:
        if code[h - 0x100000:h - 0x100000 + 4] != bytes.fromhex('000050e3'):
            warn(f'slot marker: unexpected instruction at {h:#x}')
            return
    code[at:at + len(SLOT_MARKER)] = SLOT_MARKER
    code[at + 0x30:at + 0x34] = arm_bl(va + 0x30, SET_PANE_TEXT)
    for h in SLOT_MARKER_HOOKS:
        code[h - 0x100000:h - 0x100000 + 4] = arm_bl(h, va)


# CIA build only: the game reads most files from fixed rom:/ paths (the base game) and only a
# hard-coded list from patch:/ (the update). This hook on the SDK's file open (0x1c18c0, used by every
# loader) tries patch:/<path> first for any rom:/<path>, and falls back to rom:/ if the update RomFS
# doesn't have the file, so the update RomFS works like LayeredFS.
OPEN_HOOK = bytes.fromhex(
    'b0c0d1e172005ce3b2c0d1016f005c03b4c0d1016d005c03b6c0d1013a005c031900001a'  # path starts L"rom:"?
    '37402de902dc4de260308fe20d40a0e10a50a0e3025055e2b2c0d3e0b2c0c4e0fbffff1a'  # copy L"patch"
    '063081e21f5ea0e3b2c0d3e0b2c0c4e000005ce302505512faffff1ab050c4e1'          # + ":/..." (max 248)
    '0d10a0e1000000eb020110e30200000a020c8de2070090e8000000eb'                  # try it, else original
    '83df8de23080bde8f0412de9000000ea'                                          # return; orig entry
    '700061007400630068000000')                                                 # L"patch"
OPEN_FN = 0x1c18c0


def open_hook(code, at):
    va = 0x100000 + at
    o = OPEN_FN - 0x100000
    if code[o:o + 4] != bytes.fromhex('f0412de9'):  # push {r4-r8,lr}
        warn('code: unexpected file open function')
        return
    code[at:at + len(OPEN_HOOK)] = OPEN_HOOK
    for k in (0x6c, 0x80):                          # bl orig
        code[at + k:at + k + 4] = arm_bl(va + k, va + 0x8c)
    code[at + 0x90:at + 0x94] = struct.pack('<I', 0xEA000000 | (((OPEN_FN + 4 - (va + 0x90 + 8)) >> 2) & 0xFFFFFF))
    code[o:o + 4] = struct.pack('<I', 0xEA000000 | (((va - (OPEN_FN + 8)) >> 2) & 0xFFFFFF))


EVENT_TABLE = 0x1a4fdc      # story event table (140 records x 120 bytes; see docs/CUT_CONTENT.md)


def restore_events(code):
    """Switch on the event records listed in translation/restore.py EVENTS, adding the restore flag to
    their flag conditions so they can only fire when the player turned restored content on."""
    import importlib.util
    path = TR / 'restore.py'
    if not path.exists():
        return
    spec = importlib.util.spec_from_file_location('restore', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    flag = int(mod.FLAG[2:])
    for name in getattr(mod, 'EVENTS', []):
        target = code.find(name.encode() + b'\0')
        hits = 0
        o = EVENT_TABLE
        while struct.unpack_from('<I', code, o)[0]:
            if struct.unpack_from('<I', code, o)[0] == 0x100000 + target:
                hits += 1
                struct.pack_into('<I', code, o + 4, 1)                       # enabled
                for k in range(8):                                           # first free flag slot
                    f, v = struct.unpack_from('<HH', code, o + 0x54 + 4 * k)
                    if f == 999:
                        struct.pack_into('<HH', code, o + 0x54 + 4 * k, flag, 1)
                        break
                else:
                    warn(f'restore event {name}: no free flag condition slot')
            o += 120
        if not hits:
            warn(f'restore event {name}: no record in the event table')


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
    if (TR / 'opening.tsv').exists():               # subtitled opening movie (needs ffmpeg + libass)
        import opening
        (romfs / 'sound').mkdir(parents=True, exist_ok=True)
        opening.build(romfs / 'sound' / 'ID_OP.usm', log=print)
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
