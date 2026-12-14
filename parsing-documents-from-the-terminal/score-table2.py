"""Score Table 2 of 'Attention Is All You Need' (page 8) in a Markdown output.

Ground truth is the PDF's own text layer, where exponents are already flat
(10^18 is written 1018), so neither tool is penalised for that. A BLEU score
counts if the right number is in the right row and column; a training cost
counts if its mantissa and exponent digits are right in the right column
(EN-DE or EN-FR). A cost that spans both columns in the PDF counts if it is in
either. 31 cells in all: 17 BLEU, 14 costs.

usage: python score-table2.py output.md [more.md ...]
"""
import re
import sys

TRUTH = {  # row: (BLEU EN-DE, BLEU EN-FR, cost EN-DE, cost EN-FR, cost spans both)
    "ByteNet": ("23.75", None, None, None, False),
    "Deep-Att + PosUnk [": (None, "39.2", None, "1.0|20", False),
    "GNMT + RL [": ("24.6", "39.92", "2.3|19", "1.4|20", False),
    "ConvS2S [": ("25.16", "40.46", "9.6|18", "1.5|20", False),
    "MoE": ("26.03", "40.56", "2.0|19", "1.2|20", False),
    "Deep-Att + PosUnk Ensemble": (None, "40.4", None, "8.0|20", False),
    "GNMT + RL Ensemble": ("26.30", "41.16", "1.8|20", "1.1|21", False),
    "ConvS2S Ensemble": ("26.36", "41.29", "7.7|19", "1.2|21", False),
    "Transformer (base": ("27.3", "38.1", "3.3|18", None, True),
    "Transformer (big": ("28.4", "41.8", "2.3|19", None, True),
}


def cost(cell):
    m = re.search(r"(\d\.\d)\D{0,4}10\s?(\d{2})", cell or "")
    return f"{m.group(1)}|{m.group(2)}" if m else None


def rows(md):
    out = {}
    for line in md.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        name = cells[0].replace("(9]", "[9]")
        for key in TRUTH:
            if name.startswith(key.split(" [")[0]) and (("Ensemble" in key) == ("Ensemble" in name)) \
                    and (("PosUnk" in key) == ("PosUnk" in name)):
                if key.endswith("[") and "Ensemble" in name:
                    continue
                out.setdefault(key, cells[1:])
    return out


for path in sys.argv[1:]:
    md = open(path, encoding="utf-8").read()
    got = rows(md)
    bleu = costs = 0
    misses = []
    for key, (de, fr, cde, cfr, span) in TRUTH.items():
        cells = got.get(key, [])
        c = (cells + ["", "", "", ""])[:4]
        for want, have, label in ((de, c[0], "BLEU EN-DE"), (fr, c[1], "BLEU EN-FR")):
            if want is None:
                continue
            if have.strip() == want:
                bleu += 1
            else:
                misses.append(f"{key.strip(' [(')} {label}: {have!r}")
        if span:
            if cde in (cost(c[2]), cost(c[3])):
                costs += 1
            else:
                misses.append(f"{key.strip(' [(')} cost (spans both): {c[2]!r} / {c[3]!r}")
        else:
            for want, have, label in ((cde, c[2], "cost EN-DE"), (cfr, c[3], "cost EN-FR")):
                if want is None:
                    continue
                if cost(have) == want:
                    costs += 1
                else:
                    misses.append(f"{key.strip(' [(')} {label}: {have!r}")
    print(f"{path}\n  rows found {len(got)}/10, BLEU {bleu}/17, costs {costs}/14, total {bleu + costs}/31")
    for m in misses:
        print(f"    miss: {m}")
