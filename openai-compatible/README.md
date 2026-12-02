# "OpenAI-compatible" is a leaky abstraction

The build behind the article ["OpenAI-compatible" is a leaky abstraction](https://seekanddeploy.io/news/openai-compatible-is-a-leaky-abstraction), by Idris Okonjo.

## What this is

It sends the same Chat Completions requests to several endpoints that call themselves
OpenAI-compatible. The requests are a plain answer, streaming with usage, a forced tool call (plain
and streamed), JSON mode, strict JSON schema, and two deliberate errors. The script saves the raw
responses and checks them against OpenAI's published API reference.

Backends tested on 30 November 2026:

| Endpoint | Backend | Model |
|---|---|---|
| OpenRouter (free tier) | Google AI Studio | `google/gemma-4-31b-it:free` |
| OpenRouter (free tier) | Nvidia | `nvidia/nemotron-3.5-super-vl:free` |
| OpenRouter (free tier) | Baidu | `baidu/ernie-5.5-flash-preview:free` |
| OpenRouter (free tier) | Liquid | `liquid/lfm-3-1.7b:free` |
| Ollama 0.40.19, local | Ollama | `qwen2.5:1.5b` (Q4_K_M) |
| llama.cpp `llama-server` aa631e0, local | llama.cpp | the same GGUF file as Ollama |

Not tested: OpenAI itself (no paid calls without approval) and every paid provider. This is not a
market survey. It's one endpoint that fronts several providers, plus the two common ways to serve a
model locally.

## Requirements

- Linux on x86_64. The local runs used 4 vCPU, 16 GB RAM and no GPU.
- Python 3.10 or later. Standard library only; no SDK, on purpose.
- Ollama, and llama.cpp built with the `llama-server` target.
- An OpenRouter key in `OPENROUTER_API_KEY`. The free tier allows 50 requests a day, and failed
  requests count towards that.

## Run it

```bash
ollama pull qwen2.5:1.5b
llama-server -m "$(ollama show qwen2.5:1.5b --modelfile | awk '/^FROM \//{print $2}')" \
  --alias qwen2.5-1.5b --jinja --port 8080 -t 4 -c 8192 &

python3 probe.py --target ollama   --model qwen2.5:1.5b
python3 probe.py --target ollama   --model qwen2.5:1.5b --errors-only
python3 probe.py --target llamacpp --model qwen2.5-1.5b
python3 probe.py --target llamacpp --model qwen2.5-1.5b --errors-only
python3 probe.py --target openrouter --model nvidia/nemotron-3.5-super-vl:free --delay 6
python3 probe.py --target openrouter --model nvidia/nemotron-3.5-super-vl:free --errors-only
# strict schema with OpenRouter's parameter filter turned on:
python3 probe.py --target openrouter --model google/gemma-4-31b-it:free --only json_schema \
  --extra '{"provider":{"require_parameters":true}}' --suffix __reqparams

python3 analyze.py          # writes findings.csv and findings.md
```

`results/` holds the last attempt for each test. A retry overwrites the earlier file, so earlier
429s survive only in RUN-LOG.md. OpenRouter's error bodies include an account `user_id`, which
`probe.py` replaces with `[removed]` before saving.

## Reading findings.csv

There is one row per check. The verdicts are:

- `ok`: matches OpenAI's documented shape.
- `DIFF`: it works, but differs in a way client code can trip on.
- `FAIL`: the request didn't do what it asked for.
- `n/a`: rate-limited, so the check couldn't run.
- `info`: model behaviour, not the API.

## What broke

- The Ollama installer needed `zstd`.
- No prebuilt `llama-server` could be downloaded here, so it was built from source.
- A reasoning model (qwen3:0.6b) spent its whole token budget thinking on a busy CPU, so I swapped
  it for qwen2.5:1.5b.
- 13 of the 36 OpenRouter requests got 429 from upstream free pools. Three tests never got through.
- Error bodies carried an account ID, now scrubbed.
- The first version of the checker counted model mistakes as API differences.

The full detail is in [RUN-LOG.md](RUN-LOG.md).
