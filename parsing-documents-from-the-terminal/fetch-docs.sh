#!/usr/bin/env bash
# Fetch the public test documents and make an image-only "scan" of one page.
set -euo pipefail
out="${1:-docs}"; mkdir -p "$out"; cd "$out"
curl -sSLf -o docling-tech-report.pdf https://arxiv.org/pdf/2408.09869    # Docling Technical Report, 9 pages
curl -sSLf -o attention.pdf https://arxiv.org/pdf/1706.03762v7            # Attention Is All You Need, 15 pages
curl -sSLf -o irs-w4.pdf https://www.irs.gov/pub/irs-pdf/fw4.pdf           # IRS Form W-4, US government work
# Page 8 of the paper (Table 2) rasterised at 150 dpi, grey, JPEG q75: no text layer
pdftoppm -f 8 -l 8 -r 150 -gray -jpeg -jpegopt quality=75 attention.pdf scanp8
img2pdf scanp8-*.jpg -o attention-p8-scan.pdf && rm scanp8-*.jpg
sha256sum *.pdf
