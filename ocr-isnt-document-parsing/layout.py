"""A small layout layer on top of Tesseract's word boxes.

Tesseract finds words and their boxes. This file decides structure:
1. split the page into blocks at wide vertical gaps (columns, side boxes) and tall horizontal gaps,
2. order blocks top to bottom, left to right,
3. inside a block, call it a table if most lines break into the same 3+ aligned cells.
Usage: python layout.py page.png  -> prints text, with tables as tab-separated rows
"""
import csv, io, subprocess, sys
from statistics import median

def deskew(png):
    """Try rotations from -3 to +3 degrees and keep the one whose row profile is sharpest
    (text rows line up with pixel rows, so ink per row varies most). Returns a new PNG path."""
    import numpy as np
    from PIL import Image
    im = Image.open(png).convert('L')
    small = im.resize((im.width // 2, im.height // 2))
    def sharpness(angle):
        a = np.asarray(small.rotate(angle, fillcolor=255), dtype=np.float32)
        return np.var((a < 128).sum(axis=1))
    best = max((a / 10 for a in range(-30, 31)), key=sharpness)
    out = png.replace('.png', '.deskewed.png')
    im.rotate(best, resample=Image.BILINEAR, fillcolor=255).save(out)
    return out, best

def words(png):
    png, angle = deskew(png)
    tsv = subprocess.run(['tesseract', png, '-', '--psm', '11', 'tsv'], capture_output=True, text=True, check=True).stdout
    out = []
    for r in csv.DictReader(io.StringIO(tsv), delimiter='\t', quoting=csv.QUOTE_NONE):
        if r['text'] and r['text'].strip() and float(r['conf']) > 0:
            x, y, w, h = (int(r[k]) for k in ('left', 'top', 'width', 'height'))
            out.append({'t': r['text'], 'x0': x, 'x1': x + w, 'y0': y, 'y1': y + h})
    return out

def lines_of(ws):
    """Group words into lines by vertical overlap, then sort each line left to right."""
    lines = []
    for w in sorted(ws, key=lambda w: (w['y0'] + w['y1']) / 2):
        mid = (w['y0'] + w['y1']) / 2
        for ln in lines:
            if abs(ln['mid'] - mid) < 0.5 * (w['y1'] - w['y0']):
                ln['ws'].append(w); break
        else:
            lines.append({'mid': mid, 'ws': [w]})
    return [sorted(ln['ws'], key=lambda w: w['x0']) for ln in lines]

def split(ws, axis, min_gap):
    """Cut a set of words wherever there's an empty band at least min_gap wide along one axis."""
    a0, a1 = ('x0', 'x1') if axis == 'x' else ('y0', 'y1')
    groups, cur, end = [], [], None
    for w in sorted(ws, key=lambda w: w[a0]):
        if cur and w[a0] - end > min_gap:
            groups.append(cur); cur = []
        cur.append(w); end = max(end or w[a1], w[a1]) if cur[:-1] else w[a1]
    return groups + [cur] if cur else groups

def looks_like_table(ws, h):
    """Most lines break into the same number (3+) of wide-gap cells."""
    widths = [len(cells(ln, h)) for ln in lines_of(ws)]
    return len(widths) >= 3 and max(widths) >= 3 and sum(n == max(widths) for n in widths) >= 0.6 * len(widths)

def blocks(ws, depth=0):
    """Recursive XY-cut: alternate horizontal and vertical cuts until nothing splits.
    A region that already looks like a table is never cut vertically: the gaps between
    table columns look exactly like the gutter between text columns."""
    h = median(w['y1'] - w['y0'] for w in ws)
    for axis, gap in (('y', 1.6 * h), ('x', 2.5 * h)):
        if axis == 'x' and looks_like_table(ws, h):
            return [ws]
        parts = split(ws, axis, gap)
        if len(parts) > 1 and depth < 8:
            return [b for p in parts for b in blocks(p, depth + 1)]
    return [ws]

def cells(line, h):
    """Words closer than ~one space stay in one cell ("East coast"); wider gaps start a new cell."""
    out = [[line[0]]]
    for w in line[1:]:
        (out[-1].append(w) if w['x0'] - out[-1][-1]['x1'] < 1.2 * h else out.append([w]))
    return [' '.join(x['t'] for x in c) for c in out]

def tables_first(ws, h):
    """Pull out runs of 3+ consecutive lines that split into the same number (3+) of cells.
    Done before XY-cut, because row spacing in a table is often wider than a paragraph break."""
    lns = sorted(lines_of(ws), key=lambda ln: min(w['y0'] for w in ln))
    counts = [len(cells(ln, h)) for ln in lns]
    tables, rest, i = [], [], 0
    while i < len(lns):
        j = i
        while j < len(lns) and counts[j] == counts[i]:
            j += 1
        if counts[i] >= 3 and j - i >= 3:
            tables.append(lns[i:j])
        else:
            rest += [w for ln in lns[i:j] for w in ln]
        i = j if j > i else i + 1
    return tables, rest

def render(png):
    ws = words(png)
    h = median(w['y1'] - w['y0'] for w in ws)
    tables, rest = tables_first(ws, h)
    pieces = [(min(w['y0'] for ln in t for w in ln), ['\t'.join(cells(ln, h)) for ln in t]) for t in tables]
    for b in (blocks(rest) if rest else []):
        pieces.append((min(w['y0'] for w in b), [' '.join(w['t'] for w in ln) for ln in lines_of(b)], min(w['x0'] for w in b)))
    # Blocks keep XY-cut order among themselves; tables are slotted in by their top edge.
    text_blocks = [p for p in pieces if len(p) == 3]
    out, ti = [], sorted((p for p in pieces if len(p) == 2), key=lambda p: p[0])
    for blk in text_blocks:
        while ti and ti[0][0] < blk[0]:
            out += ti.pop(0)[1]
        out += blk[1]
    for t in ti:
        out += t[1]
    return '\n'.join(out)

if __name__ == '__main__':
    print(render(sys.argv[1]))
