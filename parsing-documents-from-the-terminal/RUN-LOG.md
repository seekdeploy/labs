# Run log: parsing-documents-from-the-terminal

- **Writer:** Wren Halloran
- **Started:** 2026-12-12 (installs and first Docling run), main runs 2026-12-14
- **Environment:** SeekDeploy cloud container, Ubuntu 24.04.5 LTS, Linux 6.18 x86_64, 4 vCPU, 15 GB RAM, **no GPU**. Python 3.13.18. Each tool in its own virtualenv.
- **Versions:** Docling 2.158.0 (docling-core 2.110.0, docling-ibm-models 4.0.5, docling-parse 7.29.1, torch 2.15.0, rapidocr 3.10.1). Marker 2.2.1 (surya-ocr 0.24.1, indra-ocr 1.2.0, onnxruntime 1.32.0; no torch). Both installed with a plain `pip install`.
- **Documents** (`fetch-docs.sh`, checksums in `logs/00-docs-sha256.txt`): the Docling Technical Report (arXiv 2408.09869, 9 pages), "Attention Is All You Need" (arXiv 1706.03762v7, 15 pages), IRS Form W-4 for 2026 (5 pages, a US government work), and page 8 of the Attention paper rasterised to an image-only PDF (150 dpi, grey, JPEG quality 75; no fonts, no text layer).
- **Times:** UTC.

## Log

### 12 Dec: install

```text
pip install docling      -> 5.9 GB virtualenv, 3.0 GB of it site-packages/nvidia (CUDA libraries)
pip install marker-pdf   -> 716 MB virtualenv
```

Both exited 0. Marker 2.2.1's changelog says "`torch` and `streamlit` are no
longer dependencies", which explains most of the gap.

### 12 Dec 14:59: first Docling run

`docling --to md --to json` on the Docling report: 75 s wall, of which the
log's "Finished converting ... in 68.18 sec". On first use it fetched
`docling-project/docling-layout-heron` and `docling-project/docling-models`
from Hugging Face (`logs/08-docling-first-run-downloads.txt`), with
unauthenticated-download warnings. The cache was 506 MB afterwards. Default
image export embeds images as base64: the Markdown was 583 KB, hence
`--image-export-mode placeholder` from here on.

### 14 Dec 15:00: Marker warm-up

`marker_single` on the same report: 19 s including its first model download
(the Hugging Face cache grew from 506 to 616 MB, plus 15 MB in
`~/.cache/datalab`). Not counted below.

### 15:02–15:06: one file per call (`run.sh`, `logs/02-runs-one-file-per-call.tsv`)

```text
tool     doc                  pages  seconds  max RSS MB
docling  attention-p8-scan        1    48.41     1981
marker   attention-p8-scan        1     4.43      748
docling  attention               15    44.32     2475
marker   attention               15    14.14      891
docling  docling-tech-report      9    43.82     2554
marker   docling-tech-report      9    10.66     1015
docling  irs-w4                   5    41.84     2366
marker   irs-w4                   5     5.95      871
```

Marker ran in its default mode, which since 2.2.0 is `fast` on a CPU.

### 15:07–15:11: one call per tool for the folder (`run-batch.sh`, `logs/03-batch.txt`)

The first batch picked up a stray JPEG left in the folder (What broke #3).
After removing it:

```text
docling batch: 128.98 s, max RSS 3.0 GB   (per document: scan 11.7 s, attention 39.5 s, report 39.7 s, W-4 32.7 s)
marker  batch:  27.06 s, max RSS 1.0 GB   ("Converted 4 file(s) (30 pages) in 24.67s (1.22 pages/sec)")
```

One call for the folder took Docling 129 s against 178 s for four separate
calls, so loading models once helps, but on this CPU it still took about
five times as long as Marker for the same 30 pages.

### 15:05: Table 2 of the Attention paper (`score-table2.py`, `logs/04-table2-scores.txt`)

Ground truth is the PDF's own text layer, which already writes 10^18 as
"1018", so flattened exponents aren't held against either tool. 31 cells: 17
BLEU scores, 14 training costs. The cost check accepts any separator between
mantissa and exponent, for both tools.

```text
docling  born-digital   31/31
docling  scan           31/31
marker   born-digital   29/31   misses: the two costs that span both columns, split as "3.3" | "1018"
marker   scan           26/31   misses: the same two, plus three exponents misread (2.3 - 1010 for 2.3·10^19)
```

Every BLEU score was right in all four outputs. Docling also merged the
two-row header into "BLEU - EN-DE"; Marker kept two header rows with empty
cells.

### 15:09: formulas (`logs/05-formulas.txt`)

Docling by default writes `<!-- formula-not-decoded -->` for display
equations: seven in the Attention paper. With `--enrich-formula` equation (1)
came out as LaTeX (`\text {softmax} ( \frac { Q K ^ { T } } { \sqrt { d _ { k } } } ) V`),
at 77.24 s and 3.5 GB peak instead of 44 s and 2.4 GB. Marker writes inline
maths as LaTeX (`$d _ k$`) but turned equation (1) into a table row of plain
text: `| Attention(Q, K, V ) = softmax(QKT √ d )V | (1) |`.

### 15:10: the W-4 form (`logs/06-w4-reading-order.txt`)

Docling kept "## Step 1: Enter Personal Information" as a heading and wrote
the filing-status boxes as `- [ ]` items. Marker merged the form's
left-margin label into the field labels and side note: "Step 1: Enter Address
Does your name match the Personal name on your social security card? ...
Information City or town". No content was lost in either; I first thought
Marker had dropped the $768,700 line, but it was split across table rows.

## What broke

1. **Docling's CLI changed under me.** On 12 Dec I ran `docling --to md file`
   and it worked; `docling --help` now lists subcommands (`convert`,
   `options`, `models`, `convert-remote`), so the scripts use
   `docling convert`. Both forms ran in 2.158.0.
2. **Base64 images bloated Docling's Markdown** to 583 KB for a 9-page paper
   until I set `--image-export-mode placeholder`.
3. **A stray file in the batch.** The JPEG I made the scan from was still in
   the documents folder, and both tools happily converted it as a fifth
   document. Removed and re-run; the clean numbers are above.
4. **The BLS CPI release I wanted as a table-heavy government PDF returned
   403**, so the W-4 stands in as the government document.
5. **Hugging Face warned about unauthenticated downloads** ("Your IP address
   has downloaded a large amount without being logged in"). Both tools pull
   models from it on first run; behind a strict proxy or offline, pre-fetch them.

## Clean up

Nothing left running. Virtualenvs, model caches and converted outputs stay in
the session's scratch space. Converted outputs aren't committed because they
reproduce the papers' text; the logs keep short excerpts.
