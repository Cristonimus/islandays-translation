import sys, hashlib
from pathlib import Path
from PIL import Image
import numpy as np
d = Path(sys.argv[1]); crop = sys.argv[2] if len(sys.argv) > 2 else 'top'
prev = None; keep = []
for p in sorted(d.glob('*.png')):
    im = Image.open(p).convert('RGB')
    box = (0, 0, 400, 240) if crop == 'top' else (40, 240, 360, 480) if crop == 'bottom' else (0, 0, 400, 480)
    a = np.asarray(im.crop(box)).astype(int)
    if prev is None or np.abs(a - prev).mean() > 2.0:
        keep.append((p, im.crop(box)))
    prev = a
print(len(keep), [k[0].name for k in keep])
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 3
w, h = keep[0][1].size
sheet = Image.new('RGB', (cols * w, ((len(keep) + cols - 1) // cols) * h), 'white')
for i, (p, im) in enumerate(keep):
    sheet.paste(im, ((i % cols) * w, (i // cols) * h))
sheet.save(d.parent / (d.name + f'_{crop}.png'))
