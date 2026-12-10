# Test plan: Reducto, Extend and LlamaParse on the same documents

This is the plan for a hands-on comparison, written so it can start the day API access arrives. Nothing in this folder was run against the three services. The published piece ("Reducto, Extend and LlamaParse: what independent benchmarks actually show", 10 December 2026) relies only on published benchmarks and the vendors' own pages.

- **Writer:** Idris Okonjo
- **Written:** 2026-12-10
- **Status:** not started. No accounts and no API keys. Don't sign up for anything to run this. Keys come through the editor.

## The documents

`documents.csv` lists 20 public documents in 10 categories, two per category. All are US federal works, UK Open Government Licence, French Licence Ouverte, German official statistics reusable with attribution, or CC BY 4.0 papers. Each row has a direct URL, the pages to score, the licence and the page stating it, and what makes the document hard. Every URL returned HTTP 200 with the expected file type on 10 December 2026.

| Category | Documents | Main difficulty |
|---|---|---|
| Forms | IRS W-9, IRS 1040 | fields, checkboxes, XFA |
| Financial statements | Federal Reserve 2023, US Government FY2025 | multi-level tables, comparative columns |
| Dense tables | EIA Monthly Energy Review (2 pages), Census P60-282 (14-page table) | merged headers, tables across pages |
| Old scans | two NASA NTRS reports (1967, 1972) | typewriting, speckle, old OCR layer |
| Handwriting | two Lincoln manuscripts (Library of Congress) | 19th-century cursive, insertions |
| Maths | Copernicus NPG 2024, arXiv 2403.00970 | two columns, equations |
| Non-English | INSEE (French), Destatis (German) | number formats, hyphenation |
| Mixed layout | USGS fact sheet, EIA presentation | sidebars, charts |
| Legal | Federal Register, 12 CFR Part 1 | tiny columns, nested numbering |
| Office files | EIA XLSX, MHRA DOCX | merged cells, Word tables |

Before the first run:

1. Download every file once, record its SHA-256 in `manifest.sha256`, and keep the copies outside git. Several URLs (IRS current forms, EIA monthly files) are replaced in place, and NTRS links redirect to signed, expiring S3 URLs.
2. Write the ground truth by hand from the source pages: `truth/<id>.json`. The Library of Congress transcripts serve as ground truth for the Lincoln documents.

## Configurations to run

Run each product's documented default and its most accurate parse mode, as named on its pricing page on the day of the run. Record the exact mode names and API version headers.

| Product | Default | Most accurate | Notes |
|---|---|---|---|
| Reducto | r-1 | r-1 with agentic options | also r-1 mini, for cost |
| Extend | Parse Performance | Parse Performance | also Parse Light; send `x-extend-api-version` |
| LlamaParse | Cost-effective | Agentic Plus | also Agentic; turn caching off for repeat runs |

Run each configuration **three times** on the full set, on different days if possible, and keep every raw response.

## What to score

| Metric | How | Documents |
|---|---|---|
| Field accuracy | exact match after normalisation, against hand-written truth | forms, financial statements |
| Table cell accuracy | cell-level F1 on aligned grids, plus whether header rows survive | tables, statements, XLSX, DOCX |
| Text fidelity | normalised edit distance against the reference text | scans, handwriting, legal, non-English |
| Reading order | share of truth paragraphs found in the correct order | multi-column, slides |
| Equations | does each display equation appear, as LaTeX or text, in the right place (yes/no) | maths |
| Cost per page | pages × list price, checked against the usage the API reports | all |
| Latency | wall-clock time per document, median of three runs | all |
| Failures | errors, timeouts and empty outputs, counted separately from wrong outputs | all |

Some rules, carried over from the eval harness in `write-the-eval-before-you-pick-the-agent/`:

- **Test the scorer first.** A "parser" that returns empty output must score near zero, and a parser that returns the ground truth itself must score 100%.
- **Keep failures separate.** Errors and timeouts are not counted as wrong answers. Report them in their own column.
- **Strip identifiers.** Remove any account or request identifiers from saved responses before committing.
- **Use public documents only.** No personal or customer documents, ever.

## Open-source baselines (optional, can run now)

Docling and Marker can run locally on the same 20 documents to give a free reference line, and to check the scorer before any paid run. These results would be labelled as ours. They are not a stand-in for the three hosted services.
