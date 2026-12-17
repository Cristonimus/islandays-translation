#!/usr/bin/env python3
"""Burn translated lyrics into the opening movie (romfs sound/ID_OP.usm).

usage: python3 tools/opening.py [out.usm]      (build.py calls build())

translation/opening.tsv rows: <start>\t<end>\t<English>\t# <Japanese>   (times in seconds)

The movie is MPEG-1 video (400x240, 30 fps, 3153 frames) + ADX audio in a CRI USM container.
ffmpeg decodes the video (the game's own, or work/opening_source.mp4 if present: see ALT_SRC), draws the subtitles with libass and re-encodes MPEG-1 with
keyframes on exactly the original frames (so the seek table keeps its size). The audio is copied
untouched and tools/lib/usm.py rebuilds the container. The game's movie decoder reserves
`minbuf` bytes per frame, so every frame must stay within the original's largest frame. The average
bitrate is capped at BITRATE (chosen by testing on real hardware).
Results are cached in work/cache/opening/ (keyed by the lyrics, style and this script).
"""
import hashlib, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools' / 'lib'))
import usm

SRC = ROOT / 'work' / 'base' / 'romfs' / 'sound' / 'ID_OP.usm'
LYRICS = ROOT / 'translation' / 'opening.tsv'
CACHE = ROOT / 'work' / 'cache' / 'opening'

FONT = 'Noto Sans'
STYLE = (f'Style: Lyrics,{FONT},16,&H00FFFFFF,&H00FFFFFF,&H00301010,&H80000000,'
         '-1,0,0,0,100,100,0,0,1,1.6,0.8,2,12,12,7,1')


def load_lyrics():
    rows = []
    for ln in LYRICS.read_text(encoding='utf-8').splitlines():
        if not ln.strip() or ln.startswith('#'):
            continue
        f = ln.split('\t')
        rows.append((float(f[0]), float(f[1]), f[2]))
    return rows


def ass_time(t):
    cs = round(t * 100)
    return f'{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}'


def make_ass(rows):
    out = ['[Script Info]', 'ScriptType: v4.00+', 'PlayResX: 400', 'PlayResY: 240', 'WrapStyle: 0',
           'ScaledBorderAndShadow: yes', '', '[V4+ Styles]',
           'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, '
           'Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, '
           'Alignment, MarginL, MarginR, MarginV, Encoding', STYLE, '', '[Events]',
           'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']
    for a, b, text in rows:
        out.append(f'Dialogue: 0,{ass_time(a)},{ass_time(b)},Lyrics,,0,0,0,,{{\\fad(150,150)}}{text}')
    return '\n'.join(out) + '\n'


# Optional better source: the official opening video (1280x720, 30 fps). The game's movie is its
# centre 1200x720 scaled 3:1, frame for frame from frame 0; the source runs ~2.4 s longer (a promo
# for the game), which is dropped by keeping only as many frames as the game's movie has.
ALT_SRC = ROOT / 'work' / 'opening_source.mp4'
ALT_FILTER = 'crop=1200:720:40:0,scale=400:240:flags=lanczos'
# From frame 3061 the source fades into the promo card while the game's movie stays white; both are
# plain white (Y=235) from ~3034, so the last frames come from the game's own movie.
ALT_END = 3045
# kbps. The original averages 966. Hardware ladder test (2026-12-16): 963 clean, 1153 a barely
# noticeable audio lag near the end, 1302+ brief flicker, frames above 31 KB lag. 1100 sits between
# the two clean-ish results.
BITRATE = 1100


def gray_signature(path, prefilter, n):
    """Mean brightness of the first n frames (for checking that a source lines up)."""
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', str(path), '-an', '-vf',
                          f'setpts=N/(30*TB),{prefilter}scale=32:24,format=gray', '-fps_mode', 'passthrough',
                          '-frames:v', str(n), '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout
    return [sum(raw[i:i + 768]) / 768 for i in range(0, len(raw) - 767, 768)]


def check_alignment(n, log):
    a = gray_signature(SRC, '', n)
    b = gray_signature(ALT_SRC, ALT_FILTER + ',', n)
    if len(b) < n:
        raise RuntimeError(f'opening: {ALT_SRC.name} has {len(b)} frames, need {n}')
    da = [a[i + 1] - a[i] for i in range(n - 1)]
    db = [b[i + 1] - b[i] for i in range(n - 1)]
    ma, mb = sum(da) / len(da), sum(db) / len(db)
    num = sum((x - ma) * (y - mb) for x, y in zip(da, db))
    den = (sum((x - ma) ** 2 for x in da) * sum((y - mb) ** 2 for y in db)) ** 0.5
    corr = num / den if den else 0
    if corr < 0.9:
        raise RuntimeError(f'opening: {ALT_SRC.name} does not line up with the game movie (correlation {corr:.2f})')
    log(f'opening: using {ALT_SRC.name} (alignment {corr:.3f})')


def encode(orig, ass_path, keyframes, bitrate, tmp, alt):
    m1v = Path(tmp) / 'video.m1v'
    # a key frame is forced on the first frame at or after each time; aim half a frame early
    times = ','.join('0' if k == 0 else f'{(k - 0.5) / 30:.4f}' for k in keyframes)
    if alt:
        inputs = ['-i', str(ALT_SRC), '-i', str(SRC)]
        graph = (f'[0:v]setpts=N/(30*TB),{ALT_FILTER},trim=end_frame={ALT_END}[a];'
                 f'[1:v]setpts=N/(30*TB),trim=start_frame={ALT_END},setpts=PTS-STARTPTS[b];'
                 f"[a][b]concat=n=2:v=1:a=0,setpts=N/(30*TB),ass='{ass_path}'[v]")
    else:
        inputs = ['-i', str(SRC)]
        graph = f"[0:v]setpts=N/(30*TB),ass='{ass_path}'[v]"
    common = ['-an', '-filter_complex', graph, '-map', '[v]', '-frames:v', str(len(orig)),
              '-c:v', 'mpeg1video', '-pix_fmt', 'yuv420p', '-fps_mode', 'passthrough',
              '-g', '13', '-bf', '2', '-flags', '+cgop', '-sc_threshold', '1000000000',
              '-force_key_frames', times,
              '-b:v', f'{bitrate}k', '-maxrate', f'{bitrate * 3}k', '-bufsize', '393216',
              '-mbd', 'rd', '-trellis', '2', '-cmp', '2', '-subcmp', '2', '-qmin', '2',
              '-passlogfile', str(Path(tmp) / 'pass')]
    for n, out in ((1, '/dev/null'), (2, str(m1v))):     # two passes: same size, better bit allocation
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y'] + inputs + common +
                       ['-pass', str(n), '-f', 'mpeg1video', out], check=True)
    return usm.split_frames(m1v.read_bytes())


def build(out_path, log=print):
    rows = load_lyrics()
    ass = make_ass(rows)
    alt = ALT_SRC.exists()
    src_id = f'{ALT_SRC.stat().st_size}' if alt else 'game'
    key = hashlib.sha256((ass + src_id + Path(__file__).read_text() + (ROOT / 'tools/lib/usm.py').read_text()).encode()).hexdigest()[:16]
    cached = CACHE / f'{key}.usm'
    if cached.exists():
        Path(out_path).write_bytes(cached.read_bytes())
        log('opening: cached')
        return
    data = SRC.read_bytes()
    orig = [c.payload for c in usm.read(data) if c.sig == b'@SFV' and c.dtype == 0]
    limit = max(len(f) for f in orig)
    keyframes = [i for i, f in enumerate(orig) if usm.picture_type(f) == 'I']
    if alt:
        check_alignment(ALT_END, log)
    with tempfile.TemporaryDirectory() as tmp:
        ass_path = Path(tmp) / 'lyrics.ass'
        ass_path.write_text(ass, encoding='utf-8')
        bitrate = BITRATE
        while True:
            frames = encode(orig, ass_path, keyframes, bitrate, tmp, alt)
            if len(frames) != len(orig):
                raise RuntimeError(f'opening: encoder produced {len(frames)} frames, need {len(orig)}')
            got = [i for i, f in enumerate(frames) if usm.picture_type(f) == 'I']
            if got != keyframes:
                raise RuntimeError('opening: keyframes differ from the original')
            big = max(len(f) for f in frames)
            avg = sum(len(f) for f in frames) * 8 * 30 / len(frames) / 1000
            orig_avg = sum(len(f) for f in orig) * 8 * 30 / len(orig) / 1000
            if big <= limit and avg <= BITRATE * 1.02:
                break
            log(f'opening: largest frame {big}/{limit} bytes, {avg:.0f}/{orig_avg:.0f} kbps at {bitrate} kbps, retrying lower')
            bitrate -= 40
    new = usm.replace_video(data, frames)
    CACHE.mkdir(parents=True, exist_ok=True)
    cached.write_bytes(new)
    Path(out_path).write_bytes(new)
    log(f'opening: {len(frames)} frames, {avg:.0f} kbps (original {orig_avg:.0f}), largest frame {big}/{limit} bytes')


if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / 'build' / 'ID_OP.usm'))
