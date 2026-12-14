"""Makes a 'scanned' copy of each page: 150 dpi, rotated 1.2 degrees, with speckle noise.
Fixed seed, so the same noise every run. Usage: python scan.py <pages dir>"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

pages = Path(sys.argv[1]); rng = np.random.default_rng(7)
for name in ('two-column', 'table', 'sidebar'):
    im = Image.open(pages / f'{name}.png').convert('L')
    im = im.resize((im.width * 3 // 4, im.height * 3 // 4), Image.BILINEAR)   # 200 dpi -> 150 dpi
    im = im.rotate(1.2, resample=Image.BILINEAR, expand=True, fillcolor=255)
    a = np.asarray(im, dtype=np.int16)
    a = a + rng.normal(0, 18, a.shape).astype(np.int16)                       # sensor noise
    specks = rng.random(a.shape) < 0.002; a[specks] = 0                       # dust
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(pages / f'{name}-scan.png')
print('ok')
