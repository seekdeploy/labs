import pytest
from ledger import parse_amount
def test_suffix():
    assert parse_amount("12.50 EUR") == 1250
    assert parse_amount("-3 USD") == -300
    assert parse_amount("1,234.50 GBP") == 123450
def test_plain_still_works():
    assert parse_amount("12.50") == 1250
def test_garbage_still_rejected():
    with pytest.raises(ValueError):
        parse_amount("abc")
