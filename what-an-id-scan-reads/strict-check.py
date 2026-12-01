"""Run the mrz library's strict TD3 checker on what PassportEye read from each
variant (logs/degrade.csv), next to PassportEye's own verdict.

usage: python strict-check.py logs/degrade.csv
"""
import csv
import sys

from mrz.checker.td3 import TD3CodeChecker

for row in csv.DictReader(open(sys.argv[1])):
    if row["found"] != "yes":
        print(f"{row['variant']:<22} no MRZ found")
        continue
    raw = row["raw"].replace(" / ", "\n")
    l1, l2 = raw.split("\n")
    try:
        c = TD3CodeChecker(raw)
        bad = [k for k, ok in c.report._rep[0] if not ok]
        verdict = "valid" if bool(c) else "invalid: " + ", ".join(bad)
    except Exception as e:  # the library raises on malformed input
        verdict = f"rejected: {type(e).__name__} ({e.args[0]})"
    print(f"{row['variant']:<22} lines {len(l1)}/{len(l2)}  PassportEye checks pass={row['all_checks_pass']:<3} "
          f"wrong fields={row['fields_wrong']}\n{'':<22} mrz library: {verdict}")
