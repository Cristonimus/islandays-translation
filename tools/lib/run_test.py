#!/usr/bin/env python3
"""Run Azahar headless in gamescope with a movie; grab screenshots of the nested X display.
usage: run_test.py movie.ctm outdir seconds interval [game]

Needs gamescope, gamescopectl and azahar on PATH. Uses an isolated Azahar profile in
$ISLANDAYS_TEST_DIR (default: <repo>/.azahar-test) with az/config, az/data and az/game.cci."""
import subprocess, sys, os, time, re, signal
from pathlib import Path
S = os.environ.get('ISLANDAYS_TEST_DIR', str(Path(__file__).resolve().parents[2] / '.azahar-test'))
movie, out, secs, interval = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
game = sys.argv[5] if len(sys.argv) > 5 else f'{S}/az/game.cci'
os.makedirs(out, exist_ok=True)
for f in os.listdir(out):
    if f.endswith('.png'): os.remove(os.path.join(out, f))
env = dict(os.environ, XDG_CONFIG_HOME=f'{S}/az/config', XDG_DATA_HOME=f'{S}/az/data')
log = open(f'{out}/run.log', 'w')
p = subprocess.Popen(['gamescope', '--backend', 'headless', '-W', '400', '-H', '480', '--', 'azahar', '-f', '-p', movie, game],
                     env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
disp = None
for _ in range(100):
    time.sleep(0.1)
    m = re.search(r"wayland display '([^']+)'", open(f'{out}/run.log', errors='replace').read())
    if m: wl = m.group(1); disp = wl; break
print('display', disp)
t0 = time.time(); n = 0
try:
    while time.time() - t0 < secs:
        el = time.time() - t0
        subprocess.run(['gamescopectl', 'screenshot', f'{out}/{n:04d}_{el:05.1f}.png'],
                       env=dict(env, GAMESCOPE_WAYLAND_DISPLAY=wl), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
        n += 1
        time.sleep(max(0, interval - (time.time() - t0 - el)))
finally:
    os.killpg(p.pid, signal.SIGTERM)
    try: p.wait(5)
    except subprocess.TimeoutExpired: os.killpg(p.pid, signal.SIGKILL); p.wait()
print('shots', n)
