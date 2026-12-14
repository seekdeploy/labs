# Run log: ocr-isnt-document-parsing

- **Writer:** Sora Villanueva
- **Started:** 2026-12-14
- **Environment:** Linux cloud container, Ubuntu 24.04, x86_64, 4 vCPU, no GPU
- **Versions:** Tesseract 5.3.4 (Ubuntu package `tesseract-ocr`, English model), pdftoppm (Poppler) 24.02.0, Python 3.13, reportlab 4.4.4, numpy 2.5.5, Pillow 13.0.0

## Log

### 2026-12-14 15:05: test pages with known answers

`make_pages.py` draws three A4 pages with reportlab and writes `truth.json`: the exact reading order of every word, and the exact table cells. The text is invented. No real document is used.

- `two-column`: running header, title, two text columns, page number.
- `table`: title, a borderless 4×6 table (numbers right-aligned, one two-word cell, "East coast"), a footnote.
- `sidebar`: a paragraph with a boxed note to its right.

```text
$ python make_pages.py pages && pdftoppm -r 200 -png -singlefile two-column.pdf two-column   (and the other two)
wrote ['sidebar.pdf', 'table.pdf', 'truth.json', 'two-column.pdf']
```

The first run failed: I called `canvas.Canvas.stringWidth` as if it were a function, which needs a canvas. Fixed by using `reportlab.pdfbase.pdfmetrics.stringWidth`.

### 2026-12-14 15:08: plain Tesseract, two modes

Default mode (`--psm 3`, automatic page segmentation) on the table:

```text
Region
North
South
East coast
West
Total
Figures are invented for this test.
Ql
1,204
...
```

It read the table column by column, put the footnote in the middle, and read "Q1" as "Ql". It read both text columns and the side box in the right order.

Single-block mode (`--psm 6`) is the reverse. The table comes out row by row (`East coast 2,410 2,655 +10%`), but the columns interleave:

```text
Warehouse robots move shelves to the people Batteries are the other limit. A robot that stops
```

### 2026-12-14 15:15: my layout layer, version 1 (`history/layout-v1.py`)

Tesseract word boxes (`--psm 11 tsv`), grouped into lines, then recursive XY-cut into blocks, then a table check inside each block. Text pages came out right. The table came out one cell per line: XY-cut split it into its four columns first, because the gaps between table columns look exactly like a gutter between text columns.

### 2026-12-14 15:18: version 2 (`history/layout-v2.py`)

Added a "looks like a table" check before any vertical cut. No change. Measured why:

```text
h 21 lines 8
line tops [194, 340, 401, 462, 524, 585, 645, 737]
[1, 4, 4, 4, 4, 4, 4, 1]
```

Word height is 21 px and rows are 61 px apart, so the gap between table rows (about 40 px) is wider than my paragraph-break threshold (1.6 × 21 = 34 px). XY-cut split the rows apart before the vertical step ever saw a table.

### 2026-12-14 15:22: version 3 (`history/layout-v3.py`): tables first

Find runs of 3+ consecutive lines that split into the same number (3+) of cells, take those out as tables, then XY-cut the rest. All three clean pages came out right, including `East coast` as one cell.

### 2026-12-14 15:27: scoring, clean and "scanned"

`scan.py` makes a degraded copy of each page: 150 dpi, rotated 1.2°, Gaussian noise (σ 18) and 0.2% black specks, fixed seed 7. `score.py` scores reading order (share of true adjacent word pairs that are adjacent in the output) and table cells (share of cells found in the right row and column).

```text
clean: psm3 {two-column 1.0, sidebar 1.0, table cells 0.0}
       psm6 {two-column 0.88, sidebar 0.92, table cells 0.83}
       layout v3 {two-column 1.0, sidebar 1.0, table cells 1.0}
scan:  psm3 {two-column 0.92, sidebar 0.94, table cells 0.0}
       psm6 {two-column 0.78, sidebar 0.85, table cells 0.79}
       layout v3 {two-column 0.76, sidebar 0.81, table cells 0.0}
```

My layout layer was perfect on its own clean pages and the worst of the three on the scans. The table output on the scan was one cell per line again. Cause: over a 1,200 px row, a 1.2° tilt drops the right end by about 25 px, more than my line-grouping tolerance (half a word height), so one row became several "lines".

### 2026-12-14 15:31: version 4 (`layout.py`): deskew first

Try rotations from −3° to +3° in 0.1° steps on a half-size copy, and keep the one whose row profile has the most variance.

```text
[('table', -1.2), ('two-column', -1.2), ('sidebar', -1.9)]
```

Right for two pages (exactly undoing the 1.2° tilt), wrong for the sidebar page, which has a drawn box.

```text
$ python score.py pages "" ; python score.py pages -scan   (layout rows only; psm3 and psm6 unchanged)
clean: layout {two-column 1.0, sidebar 1.0, table cells 1.0}
scan:  layout {two-column 0.94, sidebar 0.75, table cells 0.92}
```

Full output in `results/scores-clean.json` and `results/scores-scan.json`. Running `score.py` again gives the same numbers.

## What broke

**XY-cut cut the table into columns (fixed in v3).** Expected: one table. Actual: one cell per line. The gap between table columns is the same kind of gap as a column gutter, and the gap between rows was wider than my paragraph threshold. Fix: detect tables before cutting.

**The layout layer fell apart on tilted pages (fixed in v4 for two of three pages).** Expected: scans a little worse than clean. Actual: table cells 1.0 → 0.0. A 1.2° tilt breaks line grouping. Fix: deskew first.

**Deskew picked the wrong angle on the sidebar page (not fixed).** It chose −1.9° instead of −1.2°, and reading order on that page fell from 0.81 to 0.75. My guess is that the box's drawn border dominates the row profile. The next thing I'd try is measuring skew from the text baselines in Tesseract's word boxes instead of from all the ink. I haven't tried it.

**Tesseract misreads characters on the scans.** "Q1" became "Qi", "reports" became "réports", "second." became "second:". The scores count these as broken pairs or wrong cells. I didn't try to correct them, because this build is about layout.

**Not tested:** real documents, more than three pages, other OCR engines and any hosted parsing API. The pages are made to test one thing each. Real documents mix all of them, plus fonts, stamps, handwriting and multi-page tables.

## Screenshots

None. The PDFs in `pages/` and the text in `results/` are the record. The PNGs aren't committed (8 MB); `make_pages.py`, `pdftoppm` and `scan.py` rebuild them.
