"""Degrade the specimen image the way a bad scan or phone photo would, run
PassportEye on each version, and compare what it read with the true MRZ.

The key question: when OCR misreads a character, do the check digits notice?

usage: python degrade.py work/specimen-datapage.png work/variants
"""
import csv
import io
import os
import sys

from PIL import Image, ImageFilter
from passporteye import read_mrz

TRUTH = ("PPNLDDE<BRUIJN<<WILLEKE<LISELOTTE<<<<<<<<<<<\n"
         "SPECI20245NLD8003100F3407172<<<<<<<<<<<<<<<2")
FIELDS = ["type", "country", "surname", "names", "number", "nationality",
          "date_of_birth", "sex", "expiration_date"]
TRUE_FIELDS = {"type": "PP", "country": "NLD", "surname": "DE BRUIJN", "names": "WILLEKE LISELOTTE",
               "number": "SPECI2024", "nationality": "NLD", "date_of_birth": "800310", "sex": "F",
               "expiration_date": "340717"}
# Positions covered by a check digit in TD3 line 2 (0-based); line 1 has none.
COVERED_L2 = set(range(0, 10)) | set(range(13, 20)) | set(range(21, 28)) | set(range(28, 44))

src, outdir = sys.argv[1], sys.argv[2]
os.makedirs(outdir, exist_ok=True)
base = Image.open(src).convert("RGB")


def scale(f):
    return lambda im: im.resize((round(im.width * f), round(im.height * f)), Image.LANCZOS)


def blur(r):
    return lambda im: im.filter(ImageFilter.GaussianBlur(r))


def rotate(deg):
    return lambda im: im.rotate(deg, resample=Image.BICUBIC, expand=True, fillcolor="white")


def jpeg(q):
    def f(im):
        b = io.BytesIO()
        im.save(b, "JPEG", quality=q)
        return Image.open(io.BytesIO(b.getvalue())).convert("RGB")
    return f


def chain(*fs):
    def f(im):
        for g in fs:
            im = g(im)
        return im
    return f


variants = [("original", lambda im: im)]
variants += [(f"scale {f}", scale(f)) for f in (0.75, 0.6, 0.5, 0.4)]
variants += [(f"blur {r}px", blur(r)) for r in (1, 1.5, 2, 3)]
variants += [(f"rotate {d} deg", rotate(d)) for d in (3, 7, 15, 30)]
variants += [(f"jpeg q{q}", jpeg(q)) for q in (30, 15, 8)]
variants += [("blur 1.5px + jpeg q20", chain(blur(1.5), jpeg(20))),
             ("scale 0.6 + blur 1px", chain(scale(0.6), blur(1)))]

rows = []
for name, fn in variants:
    im = fn(base)
    path = os.path.join(outdir, name.replace(" ", "_").replace("+", "and") + ".png")
    im.save(path)
    m = read_mrz(path)
    row = {"variant": name, "size": f"{im.width}x{im.height}"}
    if m is None:
        row.update(found="no", score="", fields_wrong="", all_checks_pass="", wrong_chars="", wrong_unchecked="", failed_checks="", raw="")
    else:
        d = m.to_dict()
        raw = d["raw_text"]
        wrong, unchecked = [], []
        t1, t2 = TRUTH.split("\n")
        r = raw.split("\n")
        r1, r2 = (r + ["", ""])[:2]
        for li, (t, got) in enumerate(((t1, r1), (t2, r2))):
            for i in range(max(len(t), len(got))):
                a = t[i] if i < len(t) else "∅"
                b = got[i] if i < len(got) else "∅"
                if a != b:
                    wrong.append(f"L{li + 1}:{i + 1} {a}->{b}")
                    if li == 0 or i not in COVERED_L2:
                        unchecked.append(f"L{li + 1}:{i + 1}")
        fields_wrong = [k for k in FIELDS if d.get(k) != TRUE_FIELDS[k]]
        failed = [k[6:] for k in ("valid_number", "valid_date_of_birth", "valid_expiration_date",
                                  "valid_personal_number", "valid_composite") if not d.get(k)]
        row.update(found="yes", score=d["valid_score"], wrong_chars=len(wrong),
                   wrong_unchecked=len(unchecked), failed_checks=" ".join(failed) or "none",
                   raw=raw.replace("\n", " / "), detail=" ".join(wrong),
                   fields_wrong=" ".join(f"{k}={d.get(k)!r}" for k in fields_wrong) or "none",
                   all_checks_pass="yes" if not failed else "no")
    rows.append(row)
    print(f"{name:<22} found={row['found']:<3} score={row['score']!s:<4} checks_pass={row['all_checks_pass']:<3} "
          f"failed={row['failed_checks'] or '-'}\n{'':<22} wrong fields: {row['fields_wrong'] or '-'}")

keys = ["variant", "size", "found", "score", "all_checks_pass", "fields_wrong", "wrong_chars", "wrong_unchecked", "failed_checks", "raw", "detail"]
with open("logs/degrade.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
    w.writeheader()
    for r in rows:
        w.writerow({k: r.get(k, "") for k in keys})
