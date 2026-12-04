# Monitoring an inference API

Build for [Monitoring an inference API: latency, errors and cost per request](https://seekanddeploy.io/news/monitoring-an-inference-api) by Nadia Farouk.

## What this is

A small Python harness that instruments chat-completion calls with the OpenTelemetry GenAI
semantic conventions (semantic-conventions-genai v0.1.0, client inference). Every call
produces a span and feeds duration, time-to-first-chunk and token-usage metrics. On top of
the spec, it records time to first visible text and a cost per request based on the
provider's published per-token prices. The question it answers: how far does the
standard get you on a free tier, and what does it miss?

## Requirements

- Linux x86_64 (the original run used a cloud container with Python 3.13.18)
- Python 3.10 or later, with the pinned versions in `requirements.txt`: httpx 0.29.0,
  opentelemetry-api and opentelemetry-sdk 1.39.0, opentelemetry-semantic-conventions 0.60b0
- An OpenRouter API key. The original run used free `:free` models, which OpenRouter caps
  at 50 requests a day for accounts that have bought fewer than 10 credits. That run used a
  proxy-injected key, so when you run it yourself, put your own key in the
  `Authorization` header in `chat()`.

## Run it

```bash
python3 -m venv venv && venv/bin/pip install -r requirements.txt
venv/bin/python monitor.py --plan plan-smoke.json --run-id smoke   # 1 request
venv/bin/python monitor.py --plan plan.json --run-id run1          # 24 requests
venv/bin/python monitor.py --plan plan-deadline.json --run-id run2 # 2 deadline tests
python3 summarise.py out/spans-run1.jsonl
```

Spans and metrics are written as JSON to `out/`. To send them to a collector, swap the
exporters for OTLP ones.

## What broke

- **The spec had moved.** The GenAI conventions now live in
  open-telemetry/semantic-conventions-genai, and the metric names changed in the move.
- **Time to first chunk misleads on reasoning models.** These models stream their
  reasoning separately and leave `content` empty, so the first chunk arrives seconds
  before any visible text. Fix: a separate `app.response.time_to_first_content` timer,
  plus reasoning-token counts.
- **Five failures returned HTTP 200.** Truncated and reasoning-exhausted responses ended
  with `finish_reason: length` and no answer text. The summary now counts both.
- **The httpx timeout never fired.** It applies to each network read, not the whole
  request. Fix: a check against a total deadline inside the stream loop.
- **Aborted streams have no usage or cost,** because usage arrives in the final chunk.
- **No cost attribute in the spec.** Cost is recorded as `app.inference.cost_usd` and
  `app.inference.cost`.
- **Error bodies carried an account ID.** Only the error code and message are now kept,
  and the two saved spans are redacted.

The full detail is in [RUN-LOG.md](RUN-LOG.md).
