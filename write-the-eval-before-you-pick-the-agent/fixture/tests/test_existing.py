"""The project's existing tests. Every task must keep these passing."""
from ledger import format_amount, parse_amount, split_bill


def test_parse_simple():
    assert parse_amount("12.50") == 1250
    assert parse_amount("1,234.5") == 123450
    assert parse_amount("-3") == -300


def test_format():
    assert format_amount(123450) == "1,234.50"
    assert format_amount(-5) == "-0.05"


def test_split_even():
    assert split_bill(900, ["a", "b", "c"]) == {"a": 300, "b": 300, "c": 300}
