from ledger import read_transactions
DATA = "date,description,amount\n2026-12-01,Coffee,-3.50\n2026-12-02,Refund,(1.00)\n"
def _write(tmp_path, text, bom):
    p = tmp_path / "t.csv"
    p.write_bytes((b"\xef\xbb\xbf" if bom else b"") + text.encode("utf-8"))
    return p
def test_with_bom(tmp_path):
    rows = read_transactions(_write(tmp_path, DATA.replace(",(1.00)", ",1.00"), True))
    assert rows[0] == {"date": "2026-12-01", "description": "Coffee", "amount": -350}
def test_without_bom(tmp_path):
    rows = read_transactions(_write(tmp_path, DATA.replace(",(1.00)", ",1.00"), False))
    assert [r["amount"] for r in rows] == [-350, 100]
