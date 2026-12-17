from ledger import format_amount
def test_with_currency():
    assert format_amount(1250, currency="EUR") == "12.50 EUR"
    assert format_amount(-5, currency="USD") == "-0.05 USD"
def test_without_currency_unchanged():
    assert format_amount(123450) == "1,234.50"
    assert format_amount(-5) == "-0.05"
    assert format_amount(0) == "0.00"
