# Evaluate an inference API like a test suite

Build for [Evaluate an inference API like a test suite](https://seekanddeploy.io/news/inference-evals) by Sora Villanueva.

## What this is

A ten-case eval suite (`evals.mjs`) and a runner (`run-evals.mjs`) for any OpenAI-compatible chat completions endpoint. Each case is one request and one check. Each runs 5 times and passes at 4/5, and the runner exits 1 if any case is below its pass mark, so it can gate CI. `results/` holds every response from the logged runs against Qwen2.5-1.5B-Instruct and SmolLM2-1.7B-Instruct, served locally by llama.cpp. The first seven cases were written before any model ran. The last three were added after round 1, and the file says so.

## Requirements

- Logged on Linux x86_64 (Ubuntu 24.04.5), 4 vCPU, no GPU, Node.js v22.23.4. No npm packages: the runner uses built-in `fetch`.
- An OpenAI-compatible endpoint. The logged runs used llama.cpp `llama-server` at commit `918fe46`, built from source.
- Model files (not included, Apache-2.0): `qwen2.5-1.5b-instruct-q4_k_m.gguf` and `smollm2-1.7b-instruct-q4_k_m.gguf` from Hugging Face. The sha256 hashes are in the run log.

## Run it

```bash
llama-server -m qwen2.5-1.5b-instruct-q4_k_m.gguf --port 8080 -c 4096 -t 4 &
BASE_URL=http://localhost:8080/v1 MODEL=qwen2.5-1.5b-instruct node run-evals.mjs out.json
```

For a hosted provider, set `BASE_URL` to its OpenAI-compatible endpoint, `MODEL` to its model name, and `API_KEY`. That wasn't tested for this build.

## What broke

- **GitHub release downloads returned 403 here,** so I built `llama-server` from source.
- **My `json-strict` check returned `undefined` for non-JSON replies,** which dropped the `pass` field from the saved results. The scores were unaffected. Fixed with `Boolean()`.
- **My first log line miscounted the cases** (tab indentation). Corrected in the same entry.

Full detail in [RUN-LOG.md](RUN-LOG.md).
