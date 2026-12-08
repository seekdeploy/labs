from ledger import split_bill
def test_adds_up():
    for total in (1000, 1001, 999, 7, 0, 100000):
        for n in (1, 2, 3, 7):
            people = [f"p{i}" for i in range(n)]
            assert sum(split_bill(total, people).values()) == total
def test_leftover_goes_first():
    assert split_bill(1000, ["a", "b", "c"]) == {"a": 334, "b": 333, "c": 333}
    assert split_bill(2, ["a", "b", "c"]) == {"a": 1, "b": 1, "c": 0}
