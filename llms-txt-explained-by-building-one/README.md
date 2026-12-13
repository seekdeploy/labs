# llms.txt, explained by building one

Build for the SeekDeploy piece "llms.txt, explained by building one". It does three things:

1. **Parses and lints** llms.txt files against the v2.1 spec (`parse.mjs`, `lint.mjs`).
2. **Generates** an llms.txt for the Vitest docs in two variants that differ only in link notes (`generate.mjs`).
3. **Tests** the files the way the spec suggests: give a model only the llms.txt and a question, and see whether it picks the page that answers it (`route.mjs`, `score.mjs`).

No accounts, no API keys. Models run locally through llama.cpp's OpenAI-compatible server.

## Files

| File | What it is |
|---|---|
| `parse.mjs` | Parser and linter for llms.txt v2.1 |
| `lint.mjs` | Runs the linter on files: `node lint.mjs file=url ...` |
| `generate.mjs` | Writes `out/llms-bare.txt` and `out/llms-described.txt` from a Vitest docs checkout |
| `questions.mjs` | 30 questions and the pages that answer them, written before any model run |
| `corrections.mjs` | Two targets added after the first run, reported separately |
| `route.mjs` | Asks a model which page it would fetch first for each question |
| `score.mjs` | Scores saved replies: right page, exact link, invented page |
| `inputs/vitest.dev-llms.txt` | Vitest's published llms.txt, fetched 2026-12-08 (MIT) |
| `results/` | Every model reply, one JSON file per model, file and run |
| `RUN-LOG.md` | What was run, in order, with real output |

## Run it

```sh
git clone --depth 1 --filter=blob:none --sparse https://github.com/vitest-dev/vitest.git
(cd vitest && git sparse-checkout set docs)
node generate.mjs vitest/docs out

llama-server -m qwen2.5-coder-7b-instruct-q4_k_m.gguf -c 16384 --port 8080 &
node route.mjs out/llms-described.txt described > results/described.json
node score.mjs results/*.json
```

`route.mjs` talks to any OpenAI-compatible endpoint at `BASE_URL`. `TEMP` and `SEED` set sampling.

## What it found

See `RUN-LOG.md` for the numbers and everything that went wrong, including two scorer bugs.
