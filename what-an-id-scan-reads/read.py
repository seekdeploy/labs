"""Read the MRZ of the official Dutch SPECIMEN passport and explain every field.

usage: python read.py work/specimen-datapage.png
"""
import json
import sys

from mrz.checker.td3 import TD3CodeChecker
from passporteye import read_mrz

from checkdigit import check_digit

img = sys.argv[1]

print("== 1. PassportEye (OCR with Tesseract)")
m = read_mrz(img)
if m is None:
    sys.exit("no MRZ found")
d = m.to_dict()
print(json.dumps(d, indent=1))
line1, line2 = d["raw_text"].split("\n")

print("\n== 2. Field by field (TD3: two lines of 44 characters)")
fields = [
    ("Document type", line1, 0, 2),
    ("Issuing state", line1, 2, 5),
    ("Name (surname<<given names)", line1, 5, 44),
    ("Document number", line2, 0, 9),
    ("  check digit", line2, 9, 10),
    ("Nationality", line2, 10, 13),
    ("Date of birth (YYMMDD)", line2, 13, 19),
    ("  check digit", line2, 19, 20),
    ("Sex", line2, 20, 21),
    ("Date of expiry (YYMMDD)", line2, 21, 27),
    ("  check digit", line2, 27, 28),
    ("Optional data / personal number", line2, 28, 42),
    ("  check digit", line2, 42, 43),
    ("Composite check digit", line2, 43, 44),
]
print(f"line lengths: {len(line1)}, {len(line2)}")
for name, line, a, b in fields:
    print(f"  {a + 1:>2}-{b:<2} {name:<34} {line[a:b]}")

print("\n== 3. Check digits by hand (weights 7, 3, 1)")
ours = {
    "number": check_digit(line2[0:9], show=True),
    "date_of_birth": check_digit(line2[13:19], show=True),
    "expiration_date": check_digit(line2[21:27], show=True),
    "composite": check_digit(line2[0:10] + line2[13:20] + line2[21:43], show=True),
}
printed = {"number": line2[9], "date_of_birth": line2[19], "expiration_date": line2[27], "composite": line2[43]}
for k in ours:
    print(f"  {k:<16} computed {ours[k]}  printed {printed[k]}  {'OK' if str(ours[k]) == printed[k] else 'MISMATCH'}")
print("  personal number field is all '<', so its check digit may be '<' (filler) or 0")

print("\n== 4. Independent check with the mrz library")
c = TD3CodeChecker(d["raw_text"])
print(f"  valid: {bool(c)}")
for check, ok in c.report._rep[0]:
    print(f"  {check:<26} {'ok' if ok else 'FAILED'}")
print(f"  fields: {c.fields()}")
