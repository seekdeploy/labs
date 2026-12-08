# Write the eval before you pick the agent

The build behind the article [Write the eval before you pick the agent](https://seekanddeploy.io/news/write-the-eval-before-you-pick-the-agent), by Idris Okonjo.

## What this is

It's a minimal eval harness for coding agents. Five realistic tasks run on a small codebase. Each has a hidden test the agent never sees, and the project's existing tests have to keep passing. Any agent can be plugged in. It ran on 8 December 2026 with Aider driving four models: two local ones through Ollama and two free models on OpenRouter. Two fake agents, `null` and `reference`, validate the harness itself.

| Path | What it is |
|---|---|
| `fixture/` | the codebase under test (`ledger`, a small bookkeeping library) |
| `tasks/<task>/` | `task.md` (the prompt), `test_hidden.py`, `reference/` (a known-good solution) |
| `run.py` | runs an agent on tasks and grades it; appends to `results.jsonl` and keeps every attempt in `runs/` |
| `summarize.py` | writes `summary.md` and `summary.json`, separating rate-limited runs (INFRA) from failures |

## Requirements

- Linux on x86_64. The runs used 4 vCPU, 16 GB RAM and no GPU.
- Python 3.10 or later for the harness, plus pytest in its own venv (`EVAL_PYTEST` points at it).
- To use Aider as the agent: Aider (0.86.2 was used, on Python 3.12; `EVAL_AIDER` points at it), plus Ollama and/or an OpenRouter key in `OPENROUTER_API_KEY`.

## Run it

```bash
python3 run.py --agent null          # every task must FAIL
python3 run.py --agent reference     # every task must PASS
python3 run.py --agent aider --model ollama_chat/qwen2.5-coder:3b --repeats 3
python3 run.py --agent aider --model openrouter/nvidia/nemotron-3.5-super-vl:free --repeats 2 --delay 20
python3 summarize.py
```

To use it on your own code, replace `fixture/` with a snapshot of your repository. Write a `task.md` and a `test_hidden.py` for each change you'd hand an agent, and check them with `null` and `reference` before anything else.

## Results, 8 December 2026

| Agent | Graded runs | Passed |
|---|---:|---:|
| Aider + nemotron-3.5-super-vl (free) | 10 | 10 |
| Aider + qwen2.5-coder:3b (local) | 16 | 13 |
| Aider + qwen2.5:1.5b (local) | 15 | 3 |
| Aider + gemma-4-31b (free) | 0 | 10 runs rate-limited, not graded |

Five tasks and a few repeats is a small sample. The point is the method, not a ranking.

## What broke

- Aider edits `.gitignore` unless you pass `--no-gitignore`.
- All ten Gemma runs were rate-limited upstream. A naive scorer would call that 0%.
- OpenRouter error bodies carry an account `user_id`. `run.py` strips it from transcripts.
- The 3B model returned unchanged files while Aider printed "Applied edit".
- Timeouts were first counted as infrastructure failures, then reclassified as agent failures.

The full detail is in [RUN-LOG.md](RUN-LOG.md).
