| Agent | Runs | Pass | Fail | of which timeouts | Infra | Pass rate (excl. infra) | Median agent time |
|---|---:|---:|---:|---:|---:|---:|---:|
| null | 5 | 0 | 5 | 0 | 0 | 0/5 | 0.0 s |
| reference | 5 | 5 | 0 | 0 | 0 | 5/5 | 0.0 s |
| aider + qwen2.5-coder:3b | 16 | 13 | 3 | 0 | 0 | 13/16 | 62.5 s |
| aider + nvidia/nemotron-3.5-super-vl:free | 10 | 10 | 0 | 0 | 0 | 10/10 | 22.8 s |
| aider + google/gemma-4-31b-it:free | 10 | 0 | 0 | 0 | 10 | n/a | n/a s |
| aider + qwen2.5:1.5b | 15 | 3 | 12 | 3 | 0 | 3/15 | 40.2 s |

Per task (PASS/FAIL/INFRA):

| Agent | t1-parentheses | t2-fair-split | t3-bom | t4-currency-suffix | t5-format-currency |
|---|---|---|---|---|---|
| null | 0/1/0 | 0/1/0 | 0/1/0 | 0/1/0 | 0/1/0 |
| reference | 1/0/0 | 1/0/0 | 1/0/0 | 1/0/0 | 1/0/0 |
| aider + qwen2.5-coder:3b | 4/0/0 | 3/0/0 | 3/0/0 | 0/3/0 | 3/0/0 |
| aider + nvidia/nemotron-3.5-super-vl:free | 2/0/0 | 2/0/0 | 2/0/0 | 2/0/0 | 2/0/0 |
| aider + google/gemma-4-31b-it:free | 0/0/2 | 0/0/2 | 0/0/2 | 0/0/2 | 0/0/2 |
| aider + qwen2.5:1.5b | 0/3/0 | 1/2/0 | 0/3/0 | 0/3/0 | 2/1/0 |
