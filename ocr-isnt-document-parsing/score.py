"""Scores three ways of reading each page against the ground truth from make_pages.py.

Methods:
  psm3    tesseract default page segmentation, plain text
  psm6    tesseract "single uniform block", plain text (reads straight across)
  layout  layout.py: tesseract word boxes + tables-first + XY-cut
Scores:
  order   share of the true adjacent word pairs that are adjacent in the output (1.0 = perfect order)
  cells   share of table cells found in the right row and column
Usage: python score.py <pages dir> <suffix>   (suffix "" for clean, "-scan" for degraded)
"""
import json, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import layout

pages, suffix = Path(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else ''
truth = json.loads((pages / 'truth.json').read_text())
norm = lambda t: re.sub(r'[^\w,%+-]', '', t).lower()

def run(method, png):
    if method == 'layout':
        return layout.render(str(png))
    psm = {'psm3': '3', 'psm6': '6'}[method]
    return subprocess.run(['tesseract', str(png), '-', '--psm', psm], capture_output=True, text=True).stdout

def order_score(text, true_words):
    got = [norm(w) for w in text.split()]
    pairs = {(a, b) for a, b in zip(got, got[1:])}
    want = [(norm(a), norm(b)) for a, b in zip(true_words, true_words[1:])]
    return sum(p in pairs for p in want) / len(want)

def cell_score(text, rows):
    # A row of output counts if splitting it on tabs (layout) or on 2+ spaces gives the cells.
    # Plain tesseract text has single spaces, so a row is split on single spaces as a reader would.
    found = [re.split(r'\t| {2,}', ln) if '\t' in ln else ln.split() for ln in text.splitlines() if ln.strip()]
    hit = 0
    for r, row in enumerate(rows):
        for c, cell in enumerate(row):
            hit += any(len(f) == len(row) and norm(f[c]) == norm(cell) for f in found)
    return hit / sum(len(r) for r in rows)

results = {}
for method in ('psm3', 'psm6', 'layout'):
    t = {name: run(method, pages / f'{name}{suffix}.png') for name in ('two-column', 'table', 'sidebar')}
    results[method] = {
        'two-column order': round(order_score(t['two-column'], truth['two-column']['reading_order']), 2),
        'sidebar order': round(order_score(t['sidebar'], truth['sidebar']['main'] + truth['sidebar']['side']), 2),
        'table cells': round(cell_score(t['table'], truth['table']['cells']), 2),
    }
    (pages / f'out-{method}{suffix}').mkdir(exist_ok=True)
    for name, text in t.items():
        (pages / f'out-{method}{suffix}' / f'{name}.txt').write_text(text)
print(json.dumps({'pages': suffix or 'clean', **results}, indent=1))
