# Run log: openai-compatible

- **Writer:** Idris Okonjo
- **Started:** 2026-11-30
- **Environment:** Linux 6.18 container, 4 vCPU (Intel Xeon @ 2.30GHz), 16 GB RAM, no GPU
- **Versions:** Python 3.13.18 (standard library only), Ollama 0.40.19, llama.cpp `llama-server` built from commit aa631e0 (version 1.1.0-dev), OpenRouter API on its free tier

All times are UTC and come from `date -u` or the timestamps `probe.py` prints. Every response quoted
here is in `results/`, unedited except that one account identifier OpenRouter returns in error bodies
(`user_id`) is replaced with `[removed]`.

## Log

### 2026-11-30 09:05: what I can use for free

```text
$ curl -s https://openrouter.ai/api/v1/key   (key injected by the proxy, never printed)
{'usage': 0, 'limit': 50, 'is_free_tier': True}
$ curl -s https://openrouter.ai/api/v1/models | ... count ':free' models
436 10
```

The key is on OpenRouter's free tier, so only `:free` models work, with a cap of 50 requests a day
(failed requests count). That budget decided the design: five requests per model, four models, plus
two error probes, which leaves room for retries. The local servers have no cap, so they get the same
suite with no rationing.

Which providers, and why:

- **OpenRouter**: the most common way people reach many "OpenAI-compatible" backends through one
  endpoint. The free models are served by Google AI Studio, Nvidia, Baidu and Liquid, so one
  endpoint covers four different upstream implementations.
- **Ollama** and **llama.cpp's `llama-server`**: the two most common ways to run a model locally
  behind an OpenAI-style endpoint. I ran the **same GGUF file** through both, so differences between
  them come from the server, not the model.
- Not tested: every paid provider. The OpenRouter key is free-tier only, and the plan rules out
  paid calls without approval. That means no OpenAI reference responses, so I compare against
  OpenAI's published API reference instead.

### 2026-11-30 09:05 to 09:07: installing Ollama

The official install script failed first because the container has no `zstd`:

```text
  - Debian/Ubuntu: sudo apt-get install zstd
```

Installed `zstd` with apt, re-ran the script: `ollama version is 0.40.19`.

At the same time I tried to download a prebuilt `llama-server` from GitHub releases. The request was
refused (HTTP 403 through this environment's proxy), so I cloned llama.cpp (commit aa631e0) and built
the `llama-server` target from source in the background.

### 2026-11-30 09:07: first local probe times out

```text
$ python3 probe.py --target ollama --model qwen3:0.6b
...
TimeoutError: timed out
```

At 09:10 a single manual request took 45.6 s and came back with `"content": ""`,
`"finish_reason": "length"` and the text in a non-standard `reasoning` field. qwen3 thinks before it
answers, and the llama.cpp build was using all four cores. I switched to `qwen2.5:1.5b`, which doesn't
reason, and waited for the build to finish. The qwen3 result is not in `results/`.

### 2026-11-30 09:11: OpenRouter, first model

```text
2026-11-30T09:11:13Z openrouter google/gemma-4-31b-it:free basic: HTTP 429 in 1.25s
2026-11-30T09:11:14Z openrouter google/gemma-4-31b-it:free stream: HTTP 429 in 0.11s
2026-11-30T09:11:14Z openrouter google/gemma-4-31b-it:free tools: HTTP 429 in 0.1s
2026-11-30T09:11:14Z openrouter google/gemma-4-31b-it:free json_object: HTTP 429 in 0.12s
2026-11-30T09:11:14Z openrouter google/gemma-4-31b-it:free json_schema: HTTP 200 in 2.8s
```

The 429s come from the shared free pool at Google AI Studio (`"limit_source":
"upstream_provider_shared_pool"`), not from my account. The one request that got through is the
most interesting result of the day: I asked for `response_format: json_schema` with `strict: true`,
and got **HTTP 200 with a paragraph of prose**. Nothing in the response says the schema was ignored.

OpenRouter's error bodies also include a `user_id` for the account. I added a `scrub()` step to
`probe.py`, re-wrote the files already saved, and added `--delay` to space out requests.

### 2026-11-30 09:11 to 09:12: Nvidia and Baidu

```text
2026-11-30T09:11:28Z openrouter nvidia/nemotron-3.5-super-vl:free basic: HTTP 200 in 0.45s
...
2026-11-30T09:11:57Z openrouter baidu/ernie-5.5-flash-preview:free basic: HTTP 429 in 0.82s
2026-11-30T09:12:03Z openrouter baidu/ernie-5.5-flash-preview:free stream: HTTP 200 in 3.08s
...
```

All five Nvidia requests and four of the five Baidu ones succeeded. Both models return extra
`reasoning` and `reasoning_details` fields on the message. Both streams send `finish_reason` twice,
and with `include_usage` the usage chunk still carries a choice instead of the empty `choices` list.

### 2026-11-30 09:13: Ollama and llama-server, same weights

```text
2026-11-30T09:13:09Z ollama qwen2.5:1.5b basic: HTTP 200 in 1.81s
...
2026-11-30T09:13:17Z ollama no-such-model-seekdeploy err_unknown_model: HTTP 404 in 0.01s
2026-11-30T09:13:17Z ollama qwen2.5:1.5b err_bad_param: HTTP 200 in 0.33s
```

`llama-server` was started on Ollama's own blob of `qwen2.5:1.5b` (GGUF, Q4_K_M), with `--jinja` so
tool calls are parsed:

```text
$ llama-server -m <ollama blob sha256-1837...> --alias qwen2.5-1.5b --jinja --port 8080 -t 4 -c 8192
2026-11-30T09:13:30Z llamacpp no-such-model-seekdeploy err_unknown_model: HTTP 200 in 0.29s
2026-11-30T09:13:30Z llamacpp qwen2.5-1.5b err_bad_param: HTTP 200 in 0.23s
```

`llama-server` answered a request for a model that doesn't exist with HTTP 200, served by the one
model it has loaded. Both local servers accepted `temperature: 7` (OpenAI's range is 0 to 2) and
generated text anyway. Both return `content: ""` rather than `null` alongside tool calls.

### 2026-11-30 09:13 to 09:15: OpenRouter errors, retries, a fourth model

```text
2026-11-30T09:13:39Z openrouter no-such-model-seekdeploy err_unknown_model: HTTP 400 in 0.5s
2026-11-30T09:13:44Z openrouter nvidia/nemotron-3.5-super-vl:free err_bad_param: HTTP 400 in 0.04s
2026-11-30T09:14:05Z openrouter google/gemma-4-31b-it:free basic: HTTP 200 in 0.72s
2026-11-30T09:14:20Z openrouter google/gemma-4-31b-it:free stream: HTTP 429 in 0.27s
...
2026-11-30T09:15:17Z openrouter liquid/lfm-3-1.7b:free json_schema: HTTP 200 in 1.39s
```

OpenRouter validates the request itself and returns 400 for both error probes. Its error object has
a numeric `code` (400) and no `type`; OpenAI's has a string `code` and a `type`. Liquid's
`json_schema` answer came back as HTTP 200 with **empty content**, because all 300 `max_tokens` went
to hidden reasoning (`"reasoning_tokens": 300`).

Running total at 09:15: 27 of the 50 free OpenRouter requests used, with $0 spent.

## What broke

1. **Ollama install needed `zstd`.** I expected the script to pull in what it needs. It stopped and
   printed the package to install. I installed it with apt and re-ran the script.
2. **No prebuilt llama.cpp binary.** The GitHub releases download returned 403 here. I built
   `llama-server` from source instead, which took a few minutes on four cores.
3. **The first local model was the wrong choice.** qwen3:0.6b reasons before it answers, so with a
   200-token cap it returned empty content. On a CPU shared with a compile, the first request also
   ran past my 180 s timeout. I switched to qwen2.5:1.5b.
4. **The free pool rate-limits upstream.** 10 of the 27 OpenRouter requests by 09:15 got 429 from
   the upstream provider's shared free pool, including retries spaced 15 s apart. Those tests are
   recorded as `n/a`, not as failures.
5. **The error bodies contain an account ID.** I caught this on reading the first 429 and now scrub
   it before saving.
6. **My first checker counted model mistakes as API differences.** Ollama's qwen2.5 counted "1, 2, 3,
   4, 5" with commas. That's the model, not the API, so those checks are now `info`.

## Log, continued

### 2026-11-30 09:16: streamed tool calls, locally

I added a `stream_tools` test: the same forced tool call as `tools`, but streamed. It's the case
client code finds hardest, because the call arrives in fragments.

```text
2026-11-30T09:16:55Z ollama qwen2.5:1.5b stream_tools: HTTP 200 in 3.69s
2026-11-30T09:16:59Z llamacpp qwen2.5-1.5b stream_tools: HTTP 200 in 1.5s
```

`llama-server` streamed the call as 15 deltas: id and name first, then the arguments piece by piece.
Ollama sent the whole call in **one** delta. Both fit the format, but code that only handles one of
those patterns breaks on the other. On this one run, Ollama's arguments were the tool's JSON schema
echoed back rather than values. The non-streamed Ollama call was correct, and `llama-server` got it
right on the same weights. One run doesn't separate model randomness from a server difference, so
I record it as model behaviour (`info`), not as a verdict.

I also checked OpenAI's published schema (openai/openai-openapi, `manual_spec` branch). The message
`content` is `nullable: true`, so `""` alongside tool calls isn't a spec violation. I downgraded that
check to `info`. The `Error` schema requires `type`, `message`, `param` and `code`, with `code` a
nullable string.

### 2026-11-30 09:21 to 09:24: retries, and one routing test

```text
2026-11-30T09:21:13Z openrouter nvidia/nemotron-3.5-super-vl:free stream_tools: HTTP 200 in 1.94s
2026-11-30T09:21:35Z openrouter baidu/ernie-5.5-flash-preview:free basic: HTTP 200 in 1.27s
2026-11-30T09:21:56Z openrouter baidu/ernie-5.5-flash-preview:free stream_tools: HTTP 429 in 0.56s
2026-11-30T09:22:17Z openrouter liquid/lfm-3-1.7b:free tools: HTTP 200 in 1.75s
2026-11-30T09:22:39Z openrouter liquid/lfm-3-1.7b:free stream_tools: HTTP 200 in 0.85s
2026-11-30T09:22:59Z openrouter google/gemma-4-31b-it:free stream: HTTP 200 in 1.15s
2026-11-30T09:23:31Z openrouter google/gemma-4-31b-it:free tools: HTTP 429 in 0.48s
2026-11-30T09:24:01Z openrouter google/gemma-4-31b-it:free json_object: HTTP 429 in 0.51s
2026-11-30T09:24:32Z openrouter google/gemma-4-31b-it:free json_schema__reqparams: HTTP 404 in 0.46s
```

The last line is the fix for the 09:11 surprise. I sent the same strict `json_schema` request to
Gemma with `"provider": {"require_parameters": true}`. OpenRouter then refused it:

```json
{"error": {"message": "No endpoints found that can handle the requested parameters. ...", "code": 404,
 "metadata": {"routing_funnel": [{"step": "Initial Endpoints", "endpoint_count": 1}],
 "failed_routing_step": "Filter by Parameters"}}}
```

A clear error beats a 200 with prose. OpenRouter's structured-outputs page says a model without
support "will fail with an error indicating lack of support". That's what happened with
`require_parameters` on, and not what happened without it.

Final count: 36 requests to OpenRouter today, 13 of them 429s from upstream free pools. $0 spent
(`usage: 0` on the key at 09:24). The Gemma `tools` and `json_object` tests and the Baidu
`stream_tools` test never got through, and are `n/a` in `findings.csv`.
