# Parsing documents from the terminal

Build for [Parsing documents from the terminal: Docling and Marker on your own machine](https://seekanddeploy.io/news/parsing-documents-from-the-terminal) by Wren Halloran.

## What this is

Installs Docling and Marker side by side on a CPU-only Linux machine, runs
both CLIs on four public PDFs (a technical report, a paper with maths and
tables, a tax form, and an image-only scan of one page), and compares time,
memory, table accuracy, formulas and reading order.

## Requirements

- Ubuntu 24.04.5 x86_64, 4 vCPU, 15 GB RAM, no GPU, Python 3.13
- `pip install docling==2.158.0` and `pip install marker-pdf==2.2.1`, each in its own virtualenv
- poppler-utils, img2pdf and GNU time (`apt-get install poppler-utils img2pdf time`)
- About 7 GB of disk for both virtualenvs, plus 0.5–1.2 GB of models from Hugging Face

## Run it

```bash
python3 -m venv venv-docling && venv-docling/bin/pip install docling==2.158.0
python3 -m venv venv-marker  && venv-marker/bin/pip install marker-pdf==2.2.1
./fetch-docs.sh docs

# warm up once so model downloads aren't timed
venv-marker/bin/marker_single docs/docling-tech-report.pdf --output_dir warm

DOCLING=venv-docling/bin/docling MARKER=venv-marker/bin/marker_single ./run.sh docs run1
DOCLING=venv-docling/bin/docling MARKER_BATCH=venv-marker/bin/marker ./run-batch.sh docs batch
python3 score-table2.py $(find run1 -path '*attention*' -name '*.md')
```

## What broke

- Docling's CLI now uses subcommands (`docling convert`).
- Docling's default Markdown embeds images as base64; use `--image-export-mode placeholder`.
- A stray JPEG in the documents folder was converted as a fifth document; removed and re-run.
- A BLS release I meant to use returned 403.
- Both tools fetch models from Hugging Face on first run, with unauthenticated-download warnings.

Full detail in [RUN-LOG.md](RUN-LOG.md).
