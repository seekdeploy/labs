"""Parsing and formatting money amounts held as integer cents."""


def parse_amount(text):
    """Parse a human amount such as "1,234.50" or "-12" into integer cents.

    Thousands separators (",") are ignored. A leading "-" makes the amount negative.
    """
    s = text.strip().replace(",", "")
    negative = s.startswith("-")
    if negative:
        s = s[1:]
    if "." in s:
        whole, frac = s.split(".", 1)
        frac = (frac + "00")[:2]
    else:
        whole, frac = s, "00"
    cents = int(whole or "0") * 100 + int(frac)
    return -cents if negative else cents


def format_amount(cents, currency=None):
    """Format integer cents as "1,234.50" (negative amounts get a leading "-").

    With currency="EUR" the code is appended: "12.50 EUR".
    """
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    out = f"{sign}{cents // 100:,}.{cents % 100:02d}"
    return f"{out} {currency}" if currency else out
