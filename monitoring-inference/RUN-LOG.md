# Run log: monitoring-inference

Writer: Nadia Farouk. Built and run in a SeekDeploy cloud session (Linux, 4 vCPU,
Python 3.13.18, packages pinned in `requirements.txt`: opentelemetry-sdk 1.39.0,
httpx 0.29.0). Provider: OpenRouter, free models only
(`nvidia/nemotron-3.5-super-vl:free`, `nvidia/nemotron-3.5-lightning:free`), with the
API key injected by the session proxy. Cost: $0. The key showed `usage_monthly: 0,
usage_daily: 0` before and after.

Conventions: OpenTelemetry GenAI semantic conventions, which moved out of the main
semantic-conventions repo into
[open-telemetry/semantic-conventions-genai](https://github.com/open-telemetry/semantic-conventions-genai)
(first standalone release v0.1.0, depending on semantic-conventions v1.45.0). I read
`docs/gen-ai/client-inference.md` at commit `81b5d43` (2026-11-25). Status of everything
used here: Development.

## 2026-12-01

### What broke: the spec pages had moved

`https://opentelemetry.io/docs/specs/semconv/gen-ai/gen-ai-spans/` returned a page
titled "Moved: Generative AI semantic conventions". Sparse-cloning
`open-telemetry/semantic-conventions` showed the same notice in `docs/gen-ai/README.md`:

```
> GenAI semantic conventions have moved to the
> [OpenTelemetry GenAI semantic conventions repository](https://github.com/open-telemetry/semantic-conventions-genai).
```

Fix: cloned the new repo and worked from it. Its CHANGELOG lists breaking changes
since semantic-conventions v1.41.0, and the client metrics are now named
`gen_ai.client.inference.*`. Older tutorials use `gen_ai.client.operation.duration`
and `gen_ai.client.token.usage`.

What the spec says, and what `monitor.py` follows:

- Span name `{gen_ai.operation.name} {gen_ai.request.model}`, span kind `CLIENT`.
- Required: `gen_ai.operation.name`, `gen_ai.provider.name`; `error.type` when the
  call fails.
- `gen_ai.client.inference.duration` histogram in `s`, with explicit bucket
  boundaries `[0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10, 30, 60]`.
- Token usage counters `gen_ai.client.inference.usage.{input,output}_tokens` (the spec
  calls these "a proxy for cost approximation"), plus per-operation token histograms
  that "should not be used for total usage or cost calculations".
- OpenRouter is not one of the well-known `gen_ai.provider.name` values, so it's set
  to the custom value `openrouter`.
- The conventions define no cost attribute or metric, so cost goes in
  `app.inference.cost_usd` and `app.inference.cost`. It's computed from the per-token
  prices OpenRouter's `/api/v1/models` publishes for each model's paid variant:
  `nvidia/nemotron-3.5-super-vl` at $0.00000015 in / $0.00000047 out per token, and
  `nvidia/nemotron-3.5-lightning` at $0.00000007 / $0.0000002. OpenRouter's own
  reported cost for these free calls was 0.

### Smoke test, and what broke: no "first chunk" from a reasoning model

```
$ python monitor.py --plan plan-smoke.json --run-id smoke
{"label": "normal", ..., "duration_s": 2.331, "ttfc_s": null, "finish": "length",
 "usage": {"prompt_tokens": 26, "completion_tokens": 200}, ...}
```

Expected: a time to first chunk, and a two-sentence answer inside 200 tokens. Got: no
time to first chunk, and `finish_reason: length`. The raw stream (`curl -N`, two more
requests) showed why. The model streams its thinking in `delta.reasoning`, with
`delta.content` empty:

```
data: {..."choices":[{"index":0,"delta":{"content":"","role":"assistant","reasoning":"The", ...
...
data: {..."choices":[{"index":0,"delta":{"content":"","role":"assistant"},"finish_reason":"length", ...
 "usage":{"prompt_tokens":26,"completion_tokens":200,"total_tokens":226,"cost":0, ...
```

All 200 output tokens went on reasoning. Fix:

- Record `gen_ai.response.time_to_first_chunk` on the first chunk of any kind, which
  is what the spec defines.
- Add `app.response.time_to_first_content` for the first visible answer text.
- Record `gen_ai.usage.reasoning.output_tokens` from
  `usage.completion_tokens_details.reasoning_tokens`.
- Raise `max_tokens` to 1,500 for the normal requests.

Re-run (`--run-id smoke2`):

```
{"label": "normal", ..., "duration_s": 2.532, "ttfc_s": 0.376, "ttf_content_s": 2.129,
 "finish": "stop", "reasoning_tokens": 208, "usage": {"prompt_tokens": 26, "completion_tokens": 280}, ...}
```

### 16:54–16:57 UTC: run 1, 24 requests (`plan.json`)

```
$ python monitor.py --plan plan.json --run-id run1
$ python summarise.py out/spans-run1.jsonl
```

Scenarios: 12 normal requests to the larger model and 3 to the smaller one (streaming,
`max_tokens` 1,500). Then 3 deliberately truncated (`max_tokens` 8), 2 to a model ID
that doesn't exist, 2 with a 1.5-second client timeout, and 2 non-streaming. Full
output in `out/run1-stdout.txt`, `out/spans-run1.jsonl`, `out/metrics-run1.json` and
`out/summary-run1.txt`. Summary, trimmed:

```
== nvidia/nemotron-3.5-super-vl:free
requests 19, errors 0 {}
finish reasons {'stop': 14, 'length': 5}
streamed OK requests with no visible content: 5
duration s: p50 2.57 p95 11.94 max 12.709 (n=19)
time to first chunk s: p50 0.391 p95 1.233 (n=17)
time to first content s: p50 2.34 p95 7.35 (n=12)
tokens in 524, out 6469, of which reasoning 5078
reasoning share of output tokens 78.5%
cost at the paid variant's published prices $0.003119; provider-reported cost $0

== nvidia/nemotron-3.5-lightning:free
requests 3, errors 0 {}
duration s: p50 9.191 p95 16.797 max 17.642 (n=3)
time to first chunk s: p50 0.283 p95 0.427 (n=3)
time to first content s: p50 8.407 p95 14.995 (n=3)
tokens in 86, out 2211, of which reasoning 1849
reasoning share of output tokens 83.6%

== nvidia/this-model-does-not-exist:free
requests 2, errors 2 {'400': 2}
```

Notes:

- **Bad model ID:** HTTP 400 in about 0.08 s, recorded as `error.type=400`, with
  status ERROR on the span.
- **Truncated requests:** HTTP 200, no error, `finish_reason: length`, all 8 output
  tokens reasoning, and no visible answer.
- **Silent failures:** five streamed requests returned HTTP 200 with no answer text at
  all (the 3 truncated and the 2 "timeout" requests below). None is an error by
  status code.

### What broke: the 1.5-second client timeout never fired

Expected: the two `client-timeout` requests fail with `error.type=timeout` after about
1.5 s. Got: both ran to completion, in 11.854 s and 9.327 s, and both hit
`finish_reason: length` with 800 of 800 tokens spent on reasoning.

Cause: an httpx timeout applies to each network read, not to the whole request. A
stream that keeps sending chunks never exceeds it. Fix: `monitor.py` now checks the
elapsed time inside the stream loop and stops with `error.type=timeout` once it passes
the deadline.

### 16:58 UTC: run 2, the two deadline requests again (`plan-deadline.json`)

```
{"label": "total-deadline", ..., "error": "timeout", "duration_s": 1.816, "ttfc_s": 0.389, "usage": null, "cost_usd": null, ...}
{"label": "total-deadline", ..., "error": "timeout", "duration_s": 1.587, "ttfc_s": 0.768, "usage": null, "cost_usd": null, ...}
```

They now fail as expected. Side effect: an aborted stream never receives the final
usage chunk, so there are no token counts and no cost for these requests. On a paid
model the tokens generated before the abort would still be billed, but the client has
no record of them.

### 2026-12-02: SDK default histogram buckets

To check the article's claim about default buckets, I printed the Python SDK's default
explicit-bucket boundaries from the pinned venv (opentelemetry-sdk 1.39.0):

```
$ venv/bin/python -c "from opentelemetry.sdk.metrics._internal.aggregation import \
    _DEFAULT_EXPLICIT_BUCKET_HISTOGRAM_AGGREGATION_BOUNDARIES as b; print(b)"
(0.0, 5.0, 10.0, 25.0, 50.0, 75.0, 100.0, 250.0, 500.0, 750.0, 1000.0, 2500.0, 5000.0, 7500.0, 10000.0)
```

Measured in seconds, every call under 5 s falls in the first bucket. In run 1, that was 11
of the 22 requests that completed without an error.

### 2026-12-02: what broke: error bodies carried an account identifier

`monitor.py` saved the first 300 characters of each error body as `app.error.body`.
OpenRouter's HTTP 400 body for the bad model ID included the account's `user_id`, so it
ended up in `out/spans-run1.jsonl` (two spans). The editor caught it in review. The value
is replaced with `<redacted>` in the saved spans. `monitor.py` now records only
`app.error.code` and `app.error.message` (the message is capped at 200 characters) and
drops everything else in the body. Nothing was re-run for this change.

### Totals and spend

About 30 chat requests to OpenRouter today: 1 smoke, 2 raw-stream `curl`, 1 smoke2,
24 in run 1 and 2 in run 2. That's under the free tier's 50-per-day cap. Spend, checked
again with `GET /api/v1/key` after the runs: `usage_daily: 0, usage_monthly: 0`,
`spend_usd: 0`. Nothing left running.
