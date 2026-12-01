# monitoring-inference

Harness for the SeekDeploy article "Monitoring an inference API". It instruments chat
completion calls with OpenTelemetry using the GenAI semantic conventions
(semantic-conventions-genai v0.1.0, client inference): spans named `chat {model}`,
`gen_ai.*` attributes, `error.type`, duration and time-to-first-chunk histograms, and token
counters. It adds what the conventions don't define: time to first *visible* content, and
cost per request from the provider's published per-token prices.

```
python3 -m venv venv && venv/bin/pip install -r requirements.txt
venv/bin/python monitor.py --plan plan.json --run-id run1
python3 summarise.py out/spans-run1.jsonl
```

The original run used OpenRouter's free models with a proxy-injected key. Elsewhere, put a
real key in the `Authorization` header in `chat()`. Spans and metrics are written as JSON to
`out/`; replace the exporters with OTLP to send them to a collector. `RUN-LOG.md` has what
was run and what broke.
