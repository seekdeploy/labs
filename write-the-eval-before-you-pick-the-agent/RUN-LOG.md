# Run log: write-the-eval-before-you-pick-the-agent

- **Writer:** Idris Okonjo
- **Started:** 2026-12-08
- **Environment:** Linux container, 4 vCPU, 16 GB RAM, no GPU
- **Versions:** Python 3.13 (harness), pytest 8.3.4 (grading, separate venv), Aider 0.86.2 on Python 3.12.3, Ollama 0.40.19 with `qwen2.5-coder:3b` and `qwen2.5:1.5b`, OpenRouter free tier for `nvidia/nemotron-3.5-super-vl:free` and `google/gemma-4-31b-it:free`

All times are UTC, from `date -u` or the timestamps `run.py` writes into `results.jsonl`.

## Log

### 2026-12-08 22:54: the codebase under test

I wrote `fixture/`, a deliberately small bookkeeping library (`ledger`): money parsing, bill splitting
and a CSV importer, with three existing tests. It stands in for "your own code". The tasks are the
kind of change a team actually asks an agent for, not puzzles.

There are five tasks in `tasks/`, each with a prompt (`task.md`), a hidden test the agent never sees
(`test_hidden.py`) and a reference solution (`reference/`):

| Task | Change asked for |
|---|---|
| t1-parentheses | treat "(12.50)" as negative |
| t2-fair-split | make bill shares add up to the total |
| t3-bom | read CSV files that start with a byte-order mark |
| t4-currency-suffix | accept "12.50 EUR" and "-3 USD" |
| t5-format-currency | optional currency argument on `format_amount` |

A run passes only if the hidden test **and** the existing tests pass. That's SWE-bench's rule too:
tests that must flip from fail to pass, and tests that must keep passing.

### 2026-12-08 22:55: testing the test before testing any agent

Before running an agent I checked each hidden test both ways by hand: against the untouched fixture
(every task must fail) and against the reference solution (every task must pass). All five behaved.
Then the same check through the harness, with two fake agents:

```text
20261208T225601Z null - t1-parentheses r1: FAIL (1 failed, 4 passed in 0.02s) ...
...
20261208T225603Z reference - t5-format-currency r1: PASS (5 passed in 0.01s) agent 0.0s, 10 diff lines ...
```

`null` (does nothing) failed 5 of 5, and `reference` passed 5 of 5. An eval that a do-nothing agent can
pass, or that the known-good answer can fail, is broken before it starts.

### 2026-12-08 22:56: first real run

```text
20261208T225711Z aider ollama_chat/qwen2.5-coder:3b t1-parentheses r1: PASS (5 passed in 0.01s) agent 63.7s, 5 diff lines, files ['.gitignore', 'ledger/money.py']
```

Aider added `.aider*` to `.gitignore`, which showed up as a changed file. I added `--no-gitignore` to the
Aider command. That first run stays in `results.jsonl`, because every attempt is kept.

### 2026-12-08 22:57 to 23:51: the full runs

Four agent configurations ran, all Aider 0.86.2 with a different model:

- `qwen2.5-coder:3b` locally through Ollama: 5 tasks × 3 repeats.
- `qwen2.5:1.5b` locally, a general model rather than a coding one: 5 tasks × 3 repeats.
- `nvidia/nemotron-3.5-super-vl:free` on OpenRouter: 5 tasks × 2 repeats, 20 s apart.
- `google/gemma-4-31b-it:free` on OpenRouter: 5 tasks × 2 repeats, 30 s apart.

Results are in `results.jsonl`, and `summary.md` comes from `summarize.py`.

### 2026-12-08 23:05 to 23:20: every Gemma run "failed"

```text
20261208T230533Z aider openrouter/google/gemma-4-31b-it:free t1-parentheses r1: FAIL (1 failed, 4 passed in 0.02s) agent 69.8s, 0 diff lines, files []
...
20261208T232049Z aider openrouter/google/gemma-4-31b-it:free t5-format-currency r2: FAIL (1 failed, 4 passed in 0.02s) agent 70.1s, 0 diff lines, files []
```

Ten out of ten, all with zero changed lines and about 70 seconds each. The transcripts show why: every
request got `429 ... temporarily rate-limited upstream` from Google AI Studio's shared free pool, and
Aider gave up after its retries. The model never answered once. A naive scorer reports that as "Gemma
4 31B: 0%". I added an `INFRA` outcome to `summarize.py`: a run that hit rate limits or timed out
**and** changed nothing is excluded from the pass rate. These ten runs say nothing about Gemma.

### 2026-12-08, before 23:21: account IDs in transcripts

The same 429 bodies include OpenRouter's `user_id` for the account. I caught it before those runs were
committed (the commit at 23:21 is the first to include them): `run.py` now strips it before writing a transcript, and the ten existing transcripts were
scrubbed. `grep` finds no account ID in the folder or in the branch history.

### 2026-12-08, about 23:22: the 3B model's silent no-op

`qwen2.5-coder:3b` failed t4-currency-suffix on all three repeats. In each, the model returned
`money.py` unchanged, and Aider still printed

```text
Applied edit to ledger/money.py
```

with an empty diff (`diff.patch` is 0 lines). An agent that reports success while changing nothing is
exactly what you only catch by grading the outcome.

The failure output also exposed something about the test. The first assertion,
`parse_amount("12.50 EUR") == 1250`, **passed against the untouched code**: the fraction is cut to two
characters (`"50 EUR"[:2]`), so the code worked by accident. Only `"-3 USD"` failed. A task checked with
a single example would have scored this no-op as a pass.

### 2026-12-08 23:13 to 23:51: the 1.5B general model

```text
20261208T232347Z aider ollama_chat/qwen2.5:1.5b t2-fair-split r1: FAIL (2 failed, 3 passed in 0.01s) agent 600.1s, 0 diff lines, files []
20261208T232507Z aider ollama_chat/qwen2.5:1.5b t3-bom r1: FAIL (1 failed, 4 passed in 0.02s) agent 80.1s, 57 diff lines, files ['path/to/ledger/__init__.py', ...
```

`qwen2.5:1.5b`, a general model rather than a coding model, passed 3 of 15. It failed in three different ways:
- Three runs hit the 600-second timeout with nothing changed. The transcript ends at the prompt, so I can't tell whether the model was generating endlessly or stalled.
- One run wrote new copies of the files under a made-up `path/to/ledger/` directory and left the real ones alone.
- The rest made edits that didn't satisfy the tests, or none at all.

Its passes also don't repeat: t2 passed once in three tries, and t5 passed twice. I first counted the timeouts as `INFRA`, then changed my mind. A rate limit is the provider's fault. A stuck agent is the agent's. Timeouts now count as `FAIL` and are reported in their own column.

## Final results (summary.md)

| Agent | Graded runs | Passed | Notes |
|---|---:|---:|---|
| null (does nothing) | 5 | 0 | harness check |
| reference solutions | 5 | 5 | harness check |
| Aider + nemotron-3.5-super-vl (free) | 10 | 10 | median 22.8 s |
| Aider + qwen2.5-coder:3b (local) | 16 | 13 | t4 failed 3/3, silent no-op |
| Aider + qwen2.5:1.5b (local) | 15 | 3 | 3 timeouts, 1 wrong path |
| Aider + gemma-4-31b (free) | 0 | 0 | 10 runs, all rate-limited (INFRA) |

## What broke

1. **Aider edits `.gitignore` by default.** The first real run counted `.gitignore` as a changed file.
   Fixed with `--no-gitignore`. The run is kept.
2. **Rate limits looked like model failures.** All ten Gemma runs were 429s from the upstream free
   pool. Fixed by classifying them as `INFRA` and excluding them from pass rates.
3. **Account ID in error bodies.** Scrubbed from transcripts before they were committed. `run.py` now
   does it automatically.
4. **Timeouts were first counted as infrastructure.** I reclassified them as agent failures, and they're reported in their own column.
5. **One hidden-test example passed by accident.** The test still works because it has more than one
   example, but it shows why a single example isn't enough.
