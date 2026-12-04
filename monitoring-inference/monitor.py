"""Instrument calls to an inference API with OpenTelemetry, following the GenAI semantic
conventions (open-telemetry/semantic-conventions-genai v0.1.0, "client inference").

What it records for every request:
  span    "chat {model}", kind CLIENT, with gen_ai.* attributes, error.type on failure
  metrics gen_ai.client.inference.duration                 histogram, s
          gen_ai.client.inference.time_to_first_chunk      histogram, s (streaming only)
          gen_ai.client.inference.usage.input_tokens       counter, {token}
          gen_ai.client.inference.usage.output_tokens      counter, {token}
          gen_ai.client.inference.operation.input_tokens   histogram, {token}
          gen_ai.client.inference.operation.output_tokens  histogram, {token}
  cost    the conventions define no cost attribute, so cost goes in an app-namespaced
          attribute (app.inference.cost_usd) and counter (app.inference.cost), computed
          from the provider's published per-token prices.

Spans and metrics are written as JSON lines to ./out/ so the run can be inspected without a
backend. Swap the exporters for OTLP to send them to a real collector.

The provider here is OpenRouter (free models only). In the session this was built in, the
API key is injected by a proxy, so the Authorization header carries a placeholder.
"""

import argparse
import json
import pathlib
import time

import httpx
from opentelemetry import metrics, trace
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import InMemoryMetricReader
from opentelemetry.sdk.metrics.view import ExplicitBucketHistogramAggregation, View
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor, SpanExporter, SpanExportResult
from opentelemetry.trace import SpanKind, Status, StatusCode

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "out"
API_HOST = "openrouter.ai"
API = f"https://{API_HOST}/api/v1/chat/completions"
PROVIDER = "openrouter"  # not a well-known gen_ai.provider.name value, so a custom one

# Bucket boundaries the spec says these histograms SHOULD use.
DURATION_BUCKETS = [0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10, 30, 60]
TOKEN_BUCKETS = [1, 4, 16, 64, 256, 1024, 4096, 16384, 65536, 262144, 1048576, 4194304,
                 16777216, 67108864]


class JsonlSpanExporter(SpanExporter):
    def __init__(self, path):
        self.path = path

    def export(self, spans):
        with open(self.path, "a") as f:
            for s in spans:
                f.write(json.dumps({
                    "name": s.name,
                    "kind": str(s.kind),
                    "start": s.start_time,
                    "end": s.end_time,
                    "duration_s": (s.end_time - s.start_time) / 1e9,
                    "status": str(s.status.status_code),
                    "attributes": dict(s.attributes),
                }) + "\n")
        return SpanExportResult.SUCCESS


def setup(run_id):
    OUT.mkdir(exist_ok=True)
    resource = Resource.create({"service.name": "seekdeploy-inference-demo", "app.run_id": run_id})
    tp = TracerProvider(resource=resource)
    tp.add_span_processor(SimpleSpanProcessor(JsonlSpanExporter(OUT / f"spans-{run_id}.jsonl")))
    trace.set_tracer_provider(tp)
    reader = InMemoryMetricReader()
    views = [
        View(instrument_name="gen_ai.client.inference.duration",
             aggregation=ExplicitBucketHistogramAggregation(DURATION_BUCKETS)),
        View(instrument_name="gen_ai.client.inference.time_to_first_chunk",
             aggregation=ExplicitBucketHistogramAggregation(DURATION_BUCKETS)),
        View(instrument_name="gen_ai.client.inference.operation.*",
             aggregation=ExplicitBucketHistogramAggregation(TOKEN_BUCKETS)),
    ]
    mp = MeterProvider(resource=resource, metric_readers=[reader], views=views)
    metrics.set_meter_provider(mp)
    return tp, mp, reader


class Instruments:
    def __init__(self):
        m = metrics.get_meter("seekdeploy.inference")
        self.duration = m.create_histogram("gen_ai.client.inference.duration", unit="s")
        self.ttfc = m.create_histogram("gen_ai.client.inference.time_to_first_chunk", unit="s")
        self.in_tok = m.create_counter("gen_ai.client.inference.usage.input_tokens", unit="{token}")
        self.out_tok = m.create_counter("gen_ai.client.inference.usage.output_tokens", unit="{token}")
        self.op_in = m.create_histogram("gen_ai.client.inference.operation.input_tokens", unit="{token}")
        self.op_out = m.create_histogram("gen_ai.client.inference.operation.output_tokens", unit="{token}")
        self.cost = m.create_counter("app.inference.cost", unit="USD")



def safe_error(raw):
    """Keep only error.code and error.message from an error body. Provider error bodies
    can carry account identifiers (OpenRouter's 400 included the account's user_id), so
    nothing else is recorded."""
    try:
        e = json.loads(raw) if isinstance(raw, str) else raw
    except ValueError:
        return {}
    if isinstance(e, dict) and isinstance(e.get("error"), dict):
        e = e["error"]
    out = {}
    if isinstance(e, dict):
        if e.get("code") is not None:
            out["app.error.code"] = str(e["code"])
        if e.get("message"):
            out["app.error.message"] = str(e["message"])[:200]
    return out

def chat(inst, prices, model, prompt, max_tokens=200, stream=True, timeout=60.0, label=""):
    """One instrumented chat completion. Returns a dict summary for the run log."""
    tracer = trace.get_tracer("seekdeploy.inference")
    base = {"gen_ai.operation.name": "chat", "gen_ai.provider.name": PROVIDER,
            "gen_ai.request.model": model, "server.address": API_HOST, "server.port": 443}
    body = {"model": model, "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens, "temperature": 0.2, "stream": stream}
    if stream:
        body["stream_options"] = {"include_usage": True}
    with tracer.start_as_current_span(f"chat {model}", kind=SpanKind.CLIENT) as span:
        span.set_attributes({**base, "gen_ai.request.max_tokens": max_tokens,
                             "gen_ai.request.temperature": 0.2, "gen_ai.request.stream": stream,
                             "app.scenario": label})
        t0 = time.perf_counter()
        first = None          # first chunk of any kind (what the spec measures)
        first_content = None  # first chunk with visible answer text
        usage, finish, resp_model, resp_id, err = {}, None, None, None, None
        try:
            with httpx.Client(timeout=timeout) as client:
                headers = {"Authorization": "Bearer proxy-injected"}
                if stream:
                    with client.stream("POST", API, json=body, headers=headers) as r:
                        if r.status_code >= 400:
                            r.read()
                            err = str(r.status_code)
                            span.set_attributes(safe_error(r.text))
                        else:
                            for line in r.iter_lines():
                                # httpx's timeout is per read, so a stream that keeps sending
                                # chunks never trips it. Enforce a total deadline ourselves.
                                if time.perf_counter() - t0 > timeout:
                                    err = "timeout"
                                    break
                                if not line.startswith("data: ") or line == "data: [DONE]":
                                    continue
                                chunk = json.loads(line[6:])
                                if "error" in chunk:
                                    err = str(chunk["error"].get("code", "stream_error"))
                                    span.set_attributes(safe_error(chunk["error"]))
                                    break
                                resp_model = chunk.get("model", resp_model)
                                resp_id = chunk.get("id", resp_id)
                                for c in chunk.get("choices", []):
                                    delta = c.get("delta") or {}
                                    now = time.perf_counter() - t0
                                    if first is None and (delta.get("content") or delta.get("reasoning")):
                                        first = now
                                    if first_content is None and delta.get("content"):
                                        first_content = now
                                    finish = c.get("finish_reason") or finish
                                if chunk.get("usage"):
                                    usage = chunk["usage"]
                else:
                    r = client.post(API, json=body, headers=headers)
                    if r.status_code >= 400:
                        err = str(r.status_code)
                        span.set_attributes(safe_error(r.text))
                    else:
                        d = r.json()
                        resp_model, resp_id = d.get("model"), d.get("id")
                        finish = (d.get("choices") or [{}])[0].get("finish_reason")
                        usage = d.get("usage") or {}
        except httpx.TimeoutException:
            err = "timeout"
        except httpx.HTTPError as e:
            err = type(e).__name__
        elapsed = time.perf_counter() - t0

        attrs = dict(base)
        if err:
            attrs["error.type"] = err
            span.set_attribute("error.type", err)
            span.set_status(Status(StatusCode.ERROR, err))
        if resp_model:
            span.set_attribute("gen_ai.response.model", resp_model)
        if resp_id:
            span.set_attribute("gen_ai.response.id", resp_id)
        if finish:
            span.set_attribute("gen_ai.response.finish_reasons", [finish])
        if first is not None:
            span.set_attribute("gen_ai.response.time_to_first_chunk", first)
            inst.ttfc.record(first, attrs)
        if first_content is not None:
            span.set_attribute("app.response.time_to_first_content", first_content)
        inst.duration.record(elapsed, attrs)

        cost = None
        if usage:
            pin, pout = usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)
            span.set_attribute("gen_ai.usage.input_tokens", pin)
            span.set_attribute("gen_ai.usage.output_tokens", pout)
            reasoning = (usage.get("completion_tokens_details") or {}).get("reasoning_tokens")
            if reasoning:
                span.set_attribute("gen_ai.usage.reasoning.output_tokens", reasoning)
            tok_attrs = {**attrs, "gen_ai.token.modality": "text"}
            inst.in_tok.add(pin, tok_attrs)
            inst.out_tok.add(pout, tok_attrs)
            inst.op_in.record(pin, attrs)
            inst.op_out.record(pout, attrs)
            p = prices.get(model, {"prompt": 0.0, "completion": 0.0})
            cost = pin * p["prompt"] + pout * p["completion"]
            span.set_attribute("app.inference.cost_usd", cost)
            inst.cost.add(cost, attrs)
            if "cost" in usage:  # OpenRouter reports its own billed cost when available
                span.set_attribute("app.provider.reported_cost", usage["cost"])
        return {"label": label, "model": model, "error": err, "duration_s": round(elapsed, 3),
                "ttfc_s": None if first is None else round(first, 3),
                "ttf_content_s": None if first_content is None else round(first_content, 3), "finish": finish,
                "reasoning_tokens": (usage.get("completion_tokens_details") or {}).get("reasoning_tokens") if usage else None,
                "usage": {k: usage.get(k) for k in ("prompt_tokens", "completion_tokens")} if usage else None,
                "cost_usd": cost}


def load_prices(models):
    """Per-token USD prices from OpenRouter's public model list."""
    data = httpx.get("https://openrouter.ai/api/v1/models", timeout=60).json()["data"]
    out = {}
    for m in data:
        if m["id"] in models:
            out[m["id"]] = {"prompt": float(m["pricing"]["prompt"]), "completion": float(m["pricing"]["completion"])}
    return out


def dump_metrics(reader, run_id):
    data = reader.get_metrics_data()
    rows = []
    for rm in data.resource_metrics:
        for sm in rm.scope_metrics:
            for m in sm.metrics:
                for dp in m.data.data_points:
                    row = {"name": m.name, "unit": m.unit, "attributes": dict(dp.attributes)}
                    if hasattr(dp, "bucket_counts"):
                        row.update(count=dp.count, sum=dp.sum, bounds=list(dp.explicit_bounds),
                                   buckets=list(dp.bucket_counts), min=dp.min, max=dp.max)
                    else:
                        row.update(value=dp.value)
                    rows.append(row)
    with open(OUT / f"metrics-{run_id}.json", "w") as f:
        json.dump(rows, f, indent=1)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--plan", required=True, help="JSON file listing the requests to make")
    p.add_argument("--run-id", required=True)
    a = p.parse_args()
    plan = json.loads(pathlib.Path(a.plan).read_text())
    tp, mp, reader = setup(a.run_id)
    inst = Instruments()
    prices = load_prices({r["price_as"] for r in plan if r.get("price_as")} | {r["model"] for r in plan})
    log = []
    for r in plan:
        price_table = dict(prices)
        if r.get("price_as") in prices:  # what this request would cost on the paid variant
            price_table[r["model"]] = prices[r["price_as"]]
        res = chat(inst, price_table, r["model"], r["prompt"], r.get("max_tokens", 200),
                   r.get("stream", True), r.get("timeout", 60.0), r.get("label", ""))
        res["priced_as"] = r.get("price_as", r["model"])
        log.append(res)
        print(json.dumps(res))
        time.sleep(r.get("sleep", 2))
    tp.force_flush()
    dump_metrics(reader, a.run_id)
    with open(OUT / f"requests-{a.run_id}.jsonl", "w") as f:
        for row in log:
            f.write(json.dumps(row) + "\n")


if __name__ == "__main__":
    main()
