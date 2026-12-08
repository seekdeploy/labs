
# aider chat started at 2026-12-08 23:09:46

> /home/user/aider-venv/bin/aider --model ollama_chat/qwen2.5-coder:3b --message Some bank CSV exports start with a UTF-8 byte-order mark, and `read_transactions` in ledger/importer.py then fails with KeyError: 'date'. Fix it so files with and without the byte-order mark both work. --yes-always --no-stream --no-check-update --no-analytics --no-gitignore --no-show-model-warnings --no-pretty --map-tokens 0 --no-auto-lint --no-auto-test ledger/__init__.py ledger/importer.py ledger/money.py ledger/split.py  
> Aider v0.86.2  
> Model: ollama_chat/qwen2.5-coder:3b with whole edit format  
> Git repo: .git with 12 files  
> Repo-map: disabled  
> Added ledger/__init__.py to the chat.  
> Added ledger/importer.py to the chat.  
> Added ledger/money.py to the chat.  
> Added ledger/split.py to the chat.  

#### Some bank CSV exports start with a UTF-8 byte-order mark, and `read_transactions` in ledger/importer.py then fails with KeyError: 'date'. Fix it so files with and without the byte-order mark both work.  

To fix the `read_transactions` function to handle files with and without a UTF-8 byte-order mark, we need to read the file in binary mode and then decode it to a string. This way, we can safely parse the CSV without encountering a `KeyError`.

ledger/importer.py
```
"""Reading transactions from a bank CSV export."""
import csv

from .money import parse_amount


def read_transactions(path):
    """Read a CSV with columns date,description,amount. Returns a list of dicts with amount in cents."""
    rows = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            rows.append({"date": row["date"], "description": row["description"],
                         "amount": parse_amount(row["amount"])})
    return rows
```

Explanation:
- We changed the `encoding` parameter in the `open` function to `"utf-8-sig"`.
- The `utf-8-sig` encoding automatically handles the UTF-8 byte-order mark by skipping it if present, and then decoding the rest of the file as UTF-8. This ensures that the CSV can be read correctly regardless of whether it starts with a byte-order mark or not.

> Tokens: 1.2k sent, 260 received.  
> Applied edit to ledger/importer.py  
> Commit fac4bc9 fix: handle UTF-8 byte-order mark in `read_transactions` function  


--- aider stdout/stderr ---

Aider v0.86.2
Model: ollama_chat/qwen2.5-coder:3b with whole edit format
Git repo: .git with 12 files
Repo-map: disabled
Added ledger/__init__.py to the chat.
Added ledger/importer.py to the chat.
Added ledger/money.py to the chat.
Added ledger/split.py to the chat.

To fix the `read_transactions` function to handle files with and without a UTF-8
byte-order mark, we need to read the file in binary mode and then decode it to a
string. This way, we can safely parse the CSV without encountering a `KeyError`.



ledger/importer.py

```diff
@@ -5,10 +5,10 @@
 
 
 def read_transactions(path):
     """Read a CSV with columns date,description,amount. Returns a list of dicts
with amount in cents."""
     rows = []
-    with open(path, newline="", encoding="utf-8") as f:
+    with open(path, newline="", encoding="utf-8-sig") as f:
         for row in csv.DictReader(f):
             rows.append({"date": row["date"], "description": 
row["description"],
                          "amount": parse_amount(row["amount"])})
     return rows
```



Explanation:

- We changed the `encoding` parameter in the `open` function to `"utf-8-sig"`.

- The `utf-8-sig` encoding automatically handles the UTF-8 byte-order mark by 
skipping it if present, and then decoding the rest of the file as UTF-8. This 
ensures that the CSV can be read correctly regardless of whether it starts with 
a byte-order mark or not.

Tokens: 1.2k sent, 260 received.
Applied edit to ledger/importer.py
Commit fac4bc9 fix: handle UTF-8 byte-order mark in `read_transactions` function
Warning: Input is not a terminal (fd=0).
