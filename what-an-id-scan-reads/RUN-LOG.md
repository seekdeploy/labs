# Run log: what-an-id-scan-reads

- **Writer:** Wren Halloran
- **Started:** 2026-12-01
- **Environment:** SeekDeploy cloud container, Ubuntu 24.04.5 LTS, Linux 6.18 x86_64, 4 vCPU. Outbound HTTPS goes through a proxy.
- **Versions:** Python 3.13.18, PassportEye 2.3.1 (MIT), mrz 0.6.2 (GPLv3), pytesseract 0.3.13, scikit-image 0.26.0, Pillow 13.0.0, numpy 2.5.5, Tesseract 5.3.4 with tesseract-ocr-eng 4.1.0, poppler-utils `pdfimages`.
- **Document:** only the official specimen data page in *Dutch passport features – 2024*, published by the Dutch National Office for Identity Data (RvIG). No real document, face or personal data was used. The image is downloaded by the script and not committed, and the article reproduces only the MRZ text.
- **Times:** UTC.

## Log

### 2026-12-01 17:00: finding a specimen I'm allowed to use

The obvious sources answered with a bot check, which I did not try to get past:

```text
https://www.icao.int/publications/Documents/9303_p4_cons_en.pdf   403  <title>Just a moment...</title>
https://www.icao.int/sites/default/files/publications/DocSeries/9303_p4_cons_en.pdf   403 (same)
https://www.consilium.europa.eu/prado/en/prado-start-page.html    403  cf-mitigated: challenge
web.archive.org copies                                            connection reset by the proxy
```

So no ICAO Doc 9303 text in this build. The RvIG brochure downloaded normally
(15 pages; page 3 shows the 2024 passport data page marked SPECIMEN).

### 17:19: fetch and extract

```text
$ ./fetch-specimen.sh work
3d5d7e25136247e00ab1bdbf8487e5c82f9f554caf9d4cb393572c22e2fa46aa  work/rvig-features-2024.pdf
page   num  type   width height color comp bpc  enc interp  object ID x-ppi y-ppi size ratio
   3     0 image     466   640  icc     3   8  jpeg   no      9157  0   132   132  130K  15%
image (466, 640) RGB
```

The embedded image is small: 466 px wide, so each MRZ character is about 9 px
wide. I checked the MRZ by eye on a 3x enlargement before trusting any OCR:

```text
PPNLDDE<BRUIJN<<WILLEKE<LISELOTTE<<<<<<<<<<<
SPECI20245NLD8003100F3407172<<<<<<<<<<<<<<<2
```

### 17:20: read and explain (`read.py`, `logs/02-read.txt`)

PassportEye found the zone and read it exactly, after rescaling it 3x
internally (`"method": "rescaled(3)"`, `"valid_score": 100`). The field split,
the hand-computed check digits and the mrz library's checks all agree:

```text
  number           computed 5  printed 5  OK
  date_of_birth    computed 0  printed 0  OK
  expiration_date  computed 2  printed 2  OK
  composite        computed 2  printed 2  OK
  mrz library valid: True (13 of 13 checks ok)
```

The printed page next to it carries the place of birth, date of issue, issuing
authority, the 6-digit CAN, a signature and two photos. None of those are in
the MRZ.

### 17:20: degrade the image (`degrade.py`, `logs/03-degrade.txt`, `logs/degrade.csv`)

18 versions: the original, downscaled to 75/60/50/40%, Gaussian blur 1/1.5/2/3
px, rotated 3/7/15/30 degrees, JPEG quality 30/15/8, and two combinations.
Summary:

```text
original               found=yes score=100  checks_pass=yes  wrong fields: none
scale 0.75             found=yes score=98   checks_pass=yes  wrong fields: names='WILLEKE KLISELOTTE'
scale 0.6              found=yes score=3    checks_pass=no   (7 fields wrong)
scale 0.5 / 0.4        found=no
blur 1px               found=yes score=59   checks_pass=no   surname, names, nationality wrong
blur 1.5px / 2px       found=yes, almost every field wrong, checks fail
blur 3px               found=no
rotate 3/7/15/30 deg   found=yes score=100  checks_pass=yes  wrong fields: none
jpeg q30               found=yes score=95   checks_pass=no   names='WILLEKE LISELOTTECK'
jpeg q15 / q8          checks fail
```

A second run into a fresh folder produced identical output (Tesseract is
deterministic here).

### 17:21: second opinion (`strict-check.py`, `logs/04-strict-check.txt`)

The mrz library refuses anything that isn't exactly 44 + 44 characters:

```text
scale 0.75             lines 45/44  PassportEye checks pass=yes wrong fields=names='WILLEKE KLISELOTTE'
                       mrz library: rejected: LengthError (... It should have 89 characters)
```

It accepted the original and all four rotations, and rejected the other 10 it was given (3 variants had no MRZ found).

### 17:21: which single misreads get through (`blind-spot.py`, `logs/05-blind-spot.txt`)

Simulated on the text, not produced from an image: one character changed the
way OCR typically confuses glyphs, line length kept at 44.

```text
surname J->I (line 1, pos 13)            PASSES all checks
issuing state D->O (line 1, pos 5)       caught: valid country code
sex F->M (line 2, pos 21)                PASSES all checks
date of birth 8->B (line 2, pos 14)      caught: final hash, birth date hash, birth date
date of birth 1->7 (line 2, pos 18)      caught: final hash, birth date hash, birth date
document number 0->O (line 2, pos 7)     caught: final hash, document number hash
```

## What broke

1. **No access to the standard.** Expected: download ICAO Doc 9303 Parts 3 and 4
   (MRZ layout and check digits) and the EU PRADO specimen register. Actual:
   Cloudflare challenge pages (HTTP 403) from both, and the proxy reset
   connections to web.archive.org. Not worked around: getting past a bot check
   is outside the build rules. Effect: field positions and the check-digit
   algorithm are taken from two independent open-source implementations plus
   my own code, which agree on the specimen, not from the standard's text.
2. **A wrong name with valid check digits.** At 75% scale Tesseract read the
   filler between the given names, `<`, as `<K`, giving `WILLEKE<KLISELOTTE`.
   Every check digit still matched, because the name line has none, and
   PassportEye scored it 98 of 100. Found by comparing each parsed field with
   the true values. The mrz library caught it only because the extra
   character made line 1 45 characters long.
3. **The filler character is the weak glyph.** `<` came back as `K` or `C` in the four
   mildest damaged reads (scale 0.75, blur 1 px, JPEG q30 and q15;
   logs/degrade.csv). Not fixed: it's the input.
4. **Downscaling and blur break it, rotation doesn't.** At 50% scale or 3 px
   blur PassportEye found no MRZ at all. Rotation up to 30 degrees read perfectly.

## Clean up

Nothing left running. `work/` (the brochure, the extracted image and the
degraded variants) is ignored by git and stays in the session's scratch space.
