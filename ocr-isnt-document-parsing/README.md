# OCR isn't document parsing

Build for the SeekDeploy piece of the same name. Tesseract reads characters well. Turning those characters into reading order and table cells is a separate job, and this build shows how far a 120-line layout layer gets and where it breaks.

No accounts, no API keys. Everything runs locally.

## Files

| File | What it is |
|---|---|
| `make_pages.py` | Draws three test pages (two columns, a table, a side box) and writes the ground truth |
| `scan.py` | Makes "scanned" copies: 150 dpi, 1.2° tilt, noise, fixed seed |
| `layout.py` | The layout layer: deskew, Tesseract word boxes, tables first, then XY-cut |
| `score.py` | Scores Tesseract's default mode, its single-block mode and `layout.py` |
| `history/` | Earlier versions of `layout.py`, as described in the run log |
| `pages/` | The test PDFs and `truth.json` |
| `results/` | Every output and both score files |
| `RUN-LOG.md` | What was run, in order, with real output |

## Run it

```sh
sudo apt-get install -y tesseract-ocr poppler-utils
pip install -r requirements.txt
python make_pages.py pages
for f in two-column table sidebar; do pdftoppm -r 200 -png -singlefile pages/$f.pdf pages/$f; done
python scan.py pages
python score.py pages ""      # clean pages
python score.py pages -scan   # scanned pages
```

## Results

| Pages | Method | Two-column order | Sidebar order | Table cells |
|---|---|---:|---:|---:|
| Clean | Tesseract default | 1.00 | 1.00 | 0.00 |
| Clean | Tesseract single block | 0.88 | 0.92 | 0.83 |
| Clean | layout.py | 1.00 | 1.00 | 1.00 |
| Scanned | Tesseract default | 0.92 | 0.94 | 0.00 |
| Scanned | Tesseract single block | 0.78 | 0.85 | 0.79 |
| Scanned | layout.py | 0.94 | 0.75 | 0.92 |
