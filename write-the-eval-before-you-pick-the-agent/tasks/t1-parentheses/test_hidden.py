from ledger import parse_amount
def test_parentheses_negative():
    assert parse_amount("(12.50)") == -1250
    assert parse_amount("(1,000)") == -100000
def test_plain_still_works():
    assert parse_amount("12.50") == 1250 and parse_amount("-3") == -300
