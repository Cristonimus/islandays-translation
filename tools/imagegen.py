#!/usr/bin/env python3
"""Render English replacements for image-based UI text.

usage: python3 tools/imagegen.py [--preview]

Reads translation/images.py (a list of jobs), decodes the original textures from work/, and writes
the English PNGs to translation/images/<arc>/<texture>.png (these PNGs are what the build uses, so
the build itself needs no fonts). --preview also writes work/image_preview.png (before/after).

Job kinds:
  label     the whole texture is one piece of text on transparency
  segments  several words laid out horizontally (split at transparent gaps), one string each
  region    draw text into boxes of a texture that also has art; boxes are cleared first
"""
import os, sys, runpy
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools' / 'lib'))
from darc import read_darc
from bclim import decode

FONT_BOLD = '/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc'
FONT_BLACK = '/usr/share/fonts/noto-cjk/NotoSansCJK-Black.ttc'
# Font folders searched when a configured path doesn't exist (set ISLANDAYS_FONT_DIR to add your own).
FONT_DIRS = [os.environ.get('ISLANDAYS_FONT_DIR', ''), '/usr/share/fonts', '/usr/local/share/fonts',
             os.path.expanduser('~/.local/share/fonts'), os.path.expanduser('~/.fonts'),
             os.path.expanduser('~/Library/Fonts'), '/Library/Fonts', '/System/Library/Fonts',
             os.path.join(os.environ.get('WINDIR', 'C:/Windows'), 'Fonts'),
             os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Microsoft/Windows/Fonts')]
# Equivalent file names of the same Noto Sans CJK weights in different packagings
FONT_ALIASES = {
    'NotoSansCJK-Black.ttc': ['NotoSansCJK-Black.ttc', 'NotoSansCJKjp-Black.otf', 'NotoSansJP-Black.otf',
                              'NotoSansJP-Black.ttf', 'NotoSansJP-VariableFont_wght.ttf'],
    'NotoSansCJK-Bold.ttc': ['NotoSansCJK-Bold.ttc', 'NotoSansCJKjp-Bold.otf', 'NotoSansJP-Bold.otf',
                             'NotoSansJP-Bold.ttf', 'NotoSansJP-VariableFont_wght.ttf'],
}
_font_cache = {}


def resolve_font(path):
    """Return an existing font file for `path`, searching FONT_DIRS by file name if needed."""
    if path in _font_cache:
        return _font_cache[path]
    found = path if os.path.exists(path) else None
    names = FONT_ALIASES.get(os.path.basename(path), [os.path.basename(path)])
    for d in FONT_DIRS:
        if found or not d or not os.path.isdir(d):
            continue
        for dirpath, _, files in os.walk(d):
            hit = next((n for n in names if n in files), None)
            if hit:
                found = os.path.join(dirpath, hit)
                break
    if not found:
        sys.exit(f'font not found: {os.path.basename(path)} (install Noto Sans CJK / Noto Sans JP, '
                 f'or set ISLANDAYS_FONT_DIR to the folder that contains it)')
    _font_cache[path] = found
    return found
OUT = ROOT / 'translation' / 'images'


def load_texture(arc, name):
    for src in (ROOT / 'work' / 'patch' / 'romfs' / 'Layout' / f'{arc}.arc',
                ROOT / 'work' / 'base' / 'romfs' / 'Layout' / f'{arc}.arc'):
        if src.exists():
            files = {n: b for n, b, o in read_darc(src.read_bytes())[1]}
            return decode(files[f'timg/{name}.bclim'])[0]
    raise FileNotFoundError(arc)


def analyze(im):
    """Return (fill_top, fill_bottom, outline, bbox) for a text-on-transparency image."""
    a = np.asarray(im.convert('RGBA')).astype(float)
    op = a[..., 3] > 160
    lum = a[..., :3].mean(-1)
    bright = op & (lum >= np.percentile(lum[op], 75) if op.any() else op)
    rows = [i for i in range(a.shape[0]) if bright[i].any()]
    if not rows:
        return (255, 255, 255), (255, 255, 255), (60, 60, 80), im.getbbox()
    top = a[rows[0]:rows[0] + max(1, len(rows) // 3)][bright[rows[0]:rows[0] + max(1, len(rows) // 3)]][:, :3].mean(0)
    bot = a[rows[-1] - max(1, len(rows) // 3) + 1:rows[-1] + 1][bright[rows[-1] - max(1, len(rows) // 3) + 1:rows[-1] + 1]][:, :3].mean(0)
    dark = op & (lum <= np.percentile(lum[op], 20))
    outline = a[dark][:, :3].mean(0) if dark.any() else np.array([40, 40, 60])
    return tuple(top.astype(int)), tuple(bot.astype(int)), tuple(outline.astype(int)), im.getbbox()


def render_text(text, size, height, fill_top, fill_bot, outline, align='left', font=FONT_BLACK,
                stroke=1, shadow=1, max_px=None, valign='center'):
    """Render text into a (w,h) RGBA image, shrinking/condensing to fit."""
    w, h = size
    box_w = max_px or w
    best = None
    for fs in range(int(height * 1.35), 6, -1):
        f = ImageFont.truetype(resolve_font(font), fs)
        l, t, r, b = f.getbbox(text)
        tw, th = r - l + 2 * stroke + shadow, b - t + 2 * stroke + shadow
        if th > h:
            continue
        scale = min(1.0, box_w / tw)
        if scale >= 0.78 or fs <= 9:
            best = (f, fs, scale, l, t, r, b)
            break
    f, fs, scale, l, t, r, b = best
    tw, th = r - l, b - t
    W = int(tw + 2 * stroke + shadow + 2)
    H = h
    mask = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(mask)
    oy = {'center': (H - th) / 2, 'top': stroke, 'bottom': H - th - stroke - shadow}[valign] - t
    d.text((stroke - l, oy), text, font=f, fill=255)
    stroke_mask = mask.filter(ImageFilter.MaxFilter(2 * stroke + 1)) if stroke else mask
    canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    oc = Image.new('RGBA', (W, H), tuple(outline) + (255,))
    if shadow:
        sh = Image.new('L', (W, H), 0)
        sh.paste(stroke_mask, (shadow, shadow))
        canvas.paste(oc, (0, 0), sh)
    canvas.paste(oc, (0, 0), stroke_mask)
    grad = np.zeros((H, W, 4), np.uint8)
    ys = np.clip((np.arange(H) - (oy + t)) / max(1, th), 0, 1)[:, None]
    for c in range(3):
        grad[..., c] = (np.array(fill_top[c]) * (1 - ys) + np.array(fill_bot[c]) * ys).astype(np.uint8)
    grad[..., 3] = 255
    canvas.paste(Image.fromarray(grad, 'RGBA'), (0, 0), mask)
    if scale < 1:
        canvas = canvas.resize((max(1, int(W * scale)), H), Image.LANCZOS)
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    x = {'left': 0, 'center': (w - canvas.width) // 2, 'right': w - canvas.width}[align]
    out.alpha_composite(canvas, (max(0, x), 0))
    return out


def job_label(job, im):
    ft, fb, ol, bb = analyze(im)
    ft = job.get('fill', ft); fb = job.get('fill2', job.get('fill', fb)); ol = job.get('outline', ol)
    h = (bb[3] - bb[1]) if bb else im.height
    align = job.get('align', 'left' if (bb and bb[0] <= 2) else 'center')
    return render_text(job['text'], im.size, job.get('size', h * job.get('scale', 0.9)), ft, fb, ol, align=align,
                       font=job.get('font', FONT_BLACK), stroke=job.get('stroke', 1), shadow=job.get('shadow', 1))


def split_segments(im, n):
    a = np.asarray(im)[..., 3] > 20
    cols = a.any(0)
    segs, x = [], 0
    while x < len(cols):
        if cols[x]:
            s = x
            gap = 0
            while x < len(cols) and gap < 4:
                gap = gap + 1 if not cols[x] else 0
                x += 1
            segs.append([s, x - gap])
        else:
            x += 1
    while len(segs) > n:  # merge the closest neighbours
        i = min(range(len(segs) - 1), key=lambda k: segs[k + 1][0] - segs[k][1])
        segs[i:i + 2] = [[segs[i][0], segs[i + 1][1]]]
    return segs


def job_segments(job, im):
    texts = job['texts']
    if job.get('slots'):
        sw = im.width / job['slots']
        segs = [[int(i * sw), int((i + 1) * sw)] for i in range(job['slots'])]
    else:
        segs = job.get('boxes') or split_segments(im, len(texts))
    ft, fb, ol, bb = analyze(im)
    out = Image.new('RGBA', im.size, (0, 0, 0, 0))
    for (x0, x1), t in zip(segs, texts):
        if t is None:
            out.alpha_composite(im.crop((x0, 0, x1, im.height)), (x0, 0))
            continue
        cx = (x0 + x1) // 2
        span = 1.0 if job.get('slots') else job.get('span', 1.6)
        half = int((x1 - x0) * span / 2)
        a, b = max(0, cx - half), min(im.width, cx + half)
        piece = render_text(t, (b - a, im.height), (bb[3] - bb[1]) * job.get('scale', 0.9), ft, fb, ol,
                            align='center', font=job.get('font', FONT_BLACK))
        out.alpha_composite(piece, (a, 0))
    return out


def inpaint(im, mask, iters=12):
    """Fill masked pixels from their unmasked neighbours (cheap diffusion inpainting)."""
    a = np.asarray(im.convert('RGBA')).astype(float)
    m = mask.copy()
    for _ in range(iters * 4):
        if not m.any():
            break
        acc = np.zeros_like(a); cnt = np.zeros(m.shape)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sa = np.roll(a, (dy, dx), (0, 1)); sm = np.roll(~m, (dy, dx), (0, 1))
            acc += sa * sm[..., None]; cnt += sm
        fill = m & (cnt > 0)
        a[fill] = acc[fill] / cnt[fill][:, None]
        m = m & ~fill
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


def job_region(job, im):
    out = im.convert('RGBA').copy()
    for box in job['boxes']:
        x0, y0, x1, y1 = box['rect']
        crop = out.crop((x0, y0, x1, y1))
        if box.get('clear') == 'transparent':
            out.paste(Image.new('RGBA', (x1 - x0, y1 - y0), (0, 0, 0, 0)), (x0, y0))
        elif box.get('clear') == 'inpaint':
            a = np.asarray(crop).astype(int)
            lum = a[..., :3].mean(-1)
            txt = (lum > box.get('hi', 200)) | (lum < box.get('lo', 70))
            txt = np.asarray(Image.fromarray((txt * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))) > 0
            out.paste(inpaint(crop, txt), (x0, y0))
        elif box.get('clear'):
            out.paste(Image.new('RGBA', (x1 - x0, y1 - y0), tuple(box['clear'])), (x0, y0))
        if box.get('text'):
            lines = box['text'].split('\n')
            lh = (y1 - y0) / len(lines)
            for i, ln in enumerate(lines):
                piece = render_text(ln, (x1 - x0, int(lh)), box.get('size', lh * 0.8), box.get('fill', (255, 255, 255)),
                                    box.get('fill2', box.get('fill', (255, 255, 255))), box.get('outline', (40, 40, 60)),
                                    align=box.get('align', 'center'), font=box.get('font', FONT_BLACK),
                                    stroke=box.get('stroke', 1), shadow=box.get('shadow', 1))
                out.alpha_composite(piece, (x0, int(y0 + i * lh)))
    return out


def text_mask(a, y0, y1, x0=0, x1=None):
    rgb = a[..., :3].astype(int)
    lum = rgb.mean(-1); sat = rgb.max(-1) - rgb.min(-1)
    m = (lum > 170) & (sat < 60)
    m[:y0] = False; m[y1:] = False; m[:, :x0] = False
    if x1: m[:, x1:] = False
    return m


def job_tip(job, im):
    """Tutorial panel: replace title (banner) and body text lines, keeping the art."""
    out = im.convert('RGBA')
    a = np.asarray(out)
    W = out.width
    # title in the banner (y < 40)
    tm = text_mask(a, 4, 46, 100, W - 70)
    if tm.any():
        ys, xs = np.nonzero(tm)
        tb = (xs.min() - 3, ys.min() - 3, xs.max() + 4, ys.max() + 4)
        dil = np.asarray(Image.fromarray((tm * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))) > 0
        out = inpaint(out, dil)
        cx = (tb[0] + tb[2]) // 2
        title = render_text(job['title'], (260, tb[3] - tb[1] + 6), 15, (255, 255, 255), (255, 255, 255), (0, 0, 0),
                            align='center', font=FONT_BLACK, stroke=2, shadow=0)
        out.alpha_composite(title, (cx - 130, tb[1] - 3))
    # body
    a = np.asarray(out)
    bm = text_mask(a, 44, out.height - 26, 30, W - 25)
    pics = job.get('pics', [])
    for x0, y0, x1, y1 in pics:
        bm[y0:y1, x0:x1] = False
    rows = np.nonzero(bm.any(1))[0]
    if len(rows):
        x_left = job.get('x0', int(np.nonzero(bm.any(0))[0].min()))
        y = job.get('y0', int(rows[0]) - 2)
        dil = np.asarray(Image.fromarray((bm * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))) > 0
        out = inpaint(out, dil)
        pitch = job.get('pitch_px', 15)
        for ln in job['body'].split('\n'):
            if ln.strip():
                lim = W - 30 - x_left
                for px0, py0, px1, py1 in pics:
                    if y + pitch > py0 and y < py1 and px0 > x_left:
                        lim = min(lim, px0 - x_left - 3)
                piece = render_text(ln, (lim, pitch + 2), 11.5, (255, 255, 255), (255, 255, 255), (0, 0, 0),
                                    align='left', font=FONT_BOLD, stroke=1, shadow=0)
                out.alpha_composite(piece, (x_left - 1, int(y)))
            y += pitch
    return out


def main():
    jobs = runpy.run_path(str(ROOT / 'translation' / 'images.py'))['JOBS']
    previews = []
    for job in jobs:
        im = load_texture(job['arc'], job['tex'])
        res = {'label': job_label, 'segments': job_segments, 'region': job_region, 'tip': job_tip}[job.get('kind', 'label')](job, im)
        p = OUT / job['arc'] / f"{job['tex']}.png"
        p.parent.mkdir(parents=True, exist_ok=True)
        res.save(p)
        previews.append((f"{job['arc']}/{job['tex']}", im, res))
    print(len(jobs), 'images written to', OUT)
    if '--preview' in sys.argv:
        z = 2
        W = max(i.width * 2 + 20 for _, i, _ in previews) * z
        H = sum(i.height + 14 for _, i, _ in previews) * z
        sh = Image.new('RGBA', (min(W, 2400), H), (70, 100, 160, 255))
        d = ImageDraw.Draw(sh); y = 0
        for name, a, b in previews:
            d.text((0, y), name, fill=(255, 255, 0))
            y += 12
            sh.alpha_composite(a.convert('RGBA').resize((a.width * z, a.height * z), Image.NEAREST), (0, y))
            sh.alpha_composite(b.resize((b.width * z, b.height * z), Image.NEAREST), (a.width * z + 20, y))
            y += a.height * z + 4
        sh.crop((0, 0, sh.width, y)).save(ROOT / 'work' / 'image_preview.png')


if __name__ == '__main__':
    main()
