"""Simulated OCR substitutions (not from an image): which ones do the checks catch?

Each case changes one character of the true specimen MRZ the way OCR commonly
confuses glyphs (J/I, 0/O, 8/B), keeping the line length at 44.
"""
from mrz.checker.td3 import TD3CodeChecker

TRUE = ["PPNLDDE<BRUIJN<<WILLEKE<LISELOTTE<<<<<<<<<<<",
        "SPECI20245NLD8003100F3407172<<<<<<<<<<<<<<<2"]
cases = [
    ("surname J->I (line 1, pos 13)", 0, 12, "I"),
    ("issuing state D->O (line 1, pos 5)", 0, 4, "O"),
    ("sex F->M (line 2, pos 21)", 1, 20, "M"),
    ("date of birth 8->B (line 2, pos 14)", 1, 13, "B"),
    ("date of birth 1->7 (line 2, pos 18)", 1, 17, "7"),
    ("document number 0->O (line 2, pos 7)", 1, 6, "O"),
]
for label, line, pos, ch in cases:
    lines = list(TRUE)
    lines[line] = lines[line][:pos] + ch + lines[line][pos + 1:]
    c = TD3CodeChecker("\n".join(lines))
    bad = [k for k, ok in c.report._rep[0] if not ok]
    print(f"{label:<40} {'PASSES all checks' if bool(c) else 'caught: ' + ', '.join(bad)}")
