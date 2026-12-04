"""Summarise a run from its spans file: latency percentiles, time to first chunk and to first
visible content, errors by error.type, finish reasons, tokens, and cost.

  python3 summarise.py out/spans-run1.jsonl
"""

import collections
import json
import statistics
import sys


def pct(values, p):
    if not values:
        return None
    values = sorted(values)
    k = (len(values) - 1) * p / 100
    lo, hi = int(k), min(int(k) + 1, len(values) - 1)
    return round(values[lo] + (values[hi] - values[lo]) * (k - lo), 3)


spans = [json.loads(line) for line in open(sys.argv[1])]
by_model = collections.defaultdict(list)
for s in spans:
    by_model[s["attributes"]["gen_ai.request.model"]].append(s)

print(f"{len(spans)} spans")
for model, ss in by_model.items():
    a = [s["attributes"] for s in ss]
    ok = [s for s in ss if "error.type" not in s["attributes"]]
    dur = [s["duration_s"] for s in ok]
    ttfc = [x["gen_ai.response.time_to_first_chunk"] for x in a if "gen_ai.response.time_to_first_chunk" in x]
    ttfcontent = [x["app.response.time_to_first_content"] for x in a if "app.response.time_to_first_content" in x]
    errors = collections.Counter(x.get("error.type") for x in a if "error.type" in x)
    finishes = collections.Counter(tuple(x.get("gen_ai.response.finish_reasons", ["none"]))[0] for x in a)
    tin = sum(x.get("gen_ai.usage.input_tokens", 0) for x in a)
    tout = sum(x.get("gen_ai.usage.output_tokens", 0) for x in a)
    treason = sum(x.get("gen_ai.usage.reasoning.output_tokens", 0) for x in a)
    cost = sum(x.get("app.inference.cost_usd", 0) for x in a)
    reported = sum(x.get("app.provider.reported_cost", 0) for x in a)
    empty = sum(1 for x in a if "error.type" not in x and x.get("gen_ai.request.stream")
                and "app.response.time_to_first_content" not in x)
    print(f"\n== {model}")
    print(f"requests {len(ss)}, errors {sum(errors.values())} {dict(errors)}")
    print(f"finish reasons {dict(finishes)}")
    print(f"streamed OK requests with no visible content: {empty}")
    if dur:
        print(f"duration s: p50 {pct(dur, 50)} p95 {pct(dur, 95)} max {round(max(dur), 3)} (n={len(dur)})")
    if ttfc:
        print(f"time to first chunk s: p50 {pct(ttfc, 50)} p95 {pct(ttfc, 95)} (n={len(ttfc)})")
    if ttfcontent:
        print(f"time to first content s: p50 {pct(ttfcontent, 50)} p95 {pct(ttfcontent, 95)} (n={len(ttfcontent)})")
    print(f"tokens in {tin}, out {tout}, of which reasoning {treason}")
    if tout:
        print(f"reasoning share of output tokens {round(100 * treason / tout, 1)}%")
    print(f"cost at the paid variant's published prices ${cost:.6f}; provider-reported cost ${reported}")
    ok_cost = [x.get("app.inference.cost_usd") for x in a if x.get("app.inference.cost_usd") is not None]
    if ok_cost:
        print(f"cost per request: mean ${statistics.mean(ok_cost):.6f}, max ${max(ok_cost):.6f}")
