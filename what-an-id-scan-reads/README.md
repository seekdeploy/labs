# What an ID scan actually reads

Build for [What an ID scan actually reads](https://seekanddeploy.io/news/what-an-id-scan-reads) by Wren Halloran.

## What this is

Reads the machine-readable zone (MRZ) of an official **specimen** passport with
open-source tools, explains every field, then degrades the image the way a bad
scan would and checks which misreads the MRZ's own check digits catch.

The only document used is the specimen data page in the Dutch National Office
for Identity Data's brochure *Dutch passport features – 2024* (holder
"Willeke Liselotte De Bruijn", document number SPECI2024). It is downloaded by
`fetch-specimen.sh` and not committed here. No real document, face or personal
data was used.

## Requirements

- Ubuntu 24.04.5 x86_64, Python 3.13.18
- Tesseract 5.3.4 (`apt-get install tesseract-ocr`), English model 4.1.0
- `pip install PassportEye==2.3.1 mrz==0.6.2` (pulls pytesseract 0.3.13, scikit-image 0.26.0)
- poppler-utils for `pdfimages`

## Run it

```bash
python3 -m venv venv && ./venv/bin/pip install PassportEye==2.3.1 mrz==0.6.2
./fetch-specimen.sh work                                  # brochure + page-3 image
./venv/bin/python read.py work/specimen-datapage.png      # read and explain the MRZ
./venv/bin/python degrade.py work/specimen-datapage.png work/variants   # 18 versions (original + 17 degraded)
./venv/bin/python strict-check.py logs/degrade.csv        # second opinion from the mrz library
./venv/bin/python blind-spot.py                           # simulated one-character misreads
```

## What broke

- **ICAO's Doc 9303 and the EU's PRADO register** both answered with a
  Cloudflare bot challenge (HTTP 403). Not worked around. The specimen came
  from the Dutch government's own brochure instead, and the check-digit
  algorithm was cross-checked between my code, PassportEye and mrz.
- **A misread name passed PassportEye's checks**: at 75% scale it read
  `WILLEKE<KLISELOTTE` (the filler `<` read as `<K`) with every check digit
  valid and a score of 98. The mrz library rejected the same text because
  line 1 was 45 characters long.
- **One-character misreads in the name or sex field pass every check**, in
  both libraries: those fields have no check digit.

Full detail in [RUN-LOG.md](RUN-LOG.md).
