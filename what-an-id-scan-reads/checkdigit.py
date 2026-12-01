"""The ICAO Doc 9303 MRZ check digit, written out by hand.

icao.int served a bot challenge to this environment, so this follows the
algorithm as implemented by PassportEye and mrz; read.py checks all three agree.

Characters map to values (0-9 -> 0-9, A-Z -> 10-35, '<' -> 0), are multiplied
by the repeating weights 7, 3, 1, summed, and the check digit is the sum mod 10.
It catches typing and reading errors. It is not a security feature: anyone can
compute it, so a correct check digit says nothing about whether a document is genuine.
"""

def value(c: str) -> int:
    if c.isdigit():
        return int(c)
    if "A" <= c <= "Z":
        return ord(c) - ord("A") + 10
    if c == "<":
        return 0
    raise ValueError(f"not an MRZ character: {c!r}")


def check_digit(field: str, show: bool = False) -> int:
    weights = [7, 3, 1]
    total = 0
    rows = []
    for i, c in enumerate(field):
        v, w = value(c), weights[i % 3]
        total += v * w
        rows.append(f"{c}={v}x{w}")
    if show:
        print(f"  {field!r}: {' + '.join(rows)} = {total}; {total} mod 10 = {total % 10}")
    return total % 10
