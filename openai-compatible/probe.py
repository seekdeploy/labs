#!/usr/bin/env python3
"""Send the same Chat Completions requests to several "OpenAI-compatible" endpoints and save the raw responses.

Usage:
  python3 probe.py --target ollama --model qwen3:0.6b
  python3 probe.py --target openrouter --model google/gemma-4-31b-it:free
  python3 probe.py --target openrouter --errors-only      # the two error probes (model-independent)

Every response is written to results/<target>/<model>/<test>.json with the request body, HTTP status,
selected headers and the raw body (for streams: every SSE line, in order). No API keys are written:
the Authorization header is never stored, and keys come from the environment.

Standard library only, on purpose: an SDK would normalise exactly the differences we want to see.
"""
import argparse
import json
import os
import pathlib
import re
import time
import urllib.error
import urllib.request

TARGETS = {
    # base URL, env var holding the key (None = no auth)
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY"),
    "ollama": ("http://127.0.0.1:11434/v1", None),
    "llamacpp": ("http://127.0.0.1:8080/v1", None),
}
KEEP_HEADERS = ("content-type", "x-request-id", "x-generation-id", "retry-after")

WEATHER_TOOL = {
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "Get the current weather for a city.",
        "parameters": {
            "type": "object",
            "properties": {
                "city": {"type": "string", "description": "City name, e.g. Lagos"},
                "unit": {"type": "string", "enum": ["celsius", "fahrenheit"]},
            },
            "required": ["city", "unit"],
            "additionalProperties": False,
        },
    },
}
CITY_SCHEMA = {
    "type": "object",
    "properties": {"city": {"type": "string"}, "country": {"type": "string"}, "population_millions": {"type": "number"}},
    "required": ["city", "country", "population_millions"],
    "additionalProperties": False,
}
SYSTEM = {"role": "system", "content": "You are a terse assistant. Do not think out loud."}


def tests(model):
    """The request bodies. Same for every target; only `model` changes."""
    return {
        "basic": {"model": model, "max_tokens": 200,
                  "messages": [SYSTEM, {"role": "user", "content": "Reply with exactly the word: pong"}]},
        "stream": {"model": model, "max_tokens": 200, "stream": True, "stream_options": {"include_usage": True},
                   "messages": [SYSTEM, {"role": "user", "content": "Count from 1 to 5, separated by spaces."}]},
        "tools": {"model": model, "max_tokens": 400, "tools": [WEATHER_TOOL],
                  "tool_choice": {"type": "function", "function": {"name": "get_weather"}},
                  "messages": [SYSTEM, {"role": "user", "content": "What's the weather in Lagos, in celsius?"}]},
        "stream_tools": {"model": model, "max_tokens": 400, "tools": [WEATHER_TOOL], "stream": True,
                         "stream_options": {"include_usage": True},
                         "tool_choice": {"type": "function", "function": {"name": "get_weather"}},
                         "messages": [SYSTEM, {"role": "user", "content": "What's the weather in Lagos, in celsius?"}]},
        "json_object": {"model": model, "max_tokens": 300, "response_format": {"type": "json_object"},
                        "messages": [SYSTEM, {"role": "user", "content":
                                     "Return a JSON object with keys city and country for the capital of Kenya."}]},
        "json_schema": {"model": model, "max_tokens": 300,
                        "response_format": {"type": "json_schema",
                                            "json_schema": {"name": "city", "strict": True, "schema": CITY_SCHEMA}},
                        "messages": [SYSTEM, {"role": "user", "content": "Describe Nairobi."}]},
    }


def error_tests(model):
    return {
        "err_unknown_model": {"model": "no-such-model-seekdeploy", "max_tokens": 5,
                              "messages": [{"role": "user", "content": "hi"}]},
        "err_bad_param": {"model": model, "max_tokens": 5, "temperature": 7,
                          "messages": [{"role": "user", "content": "hi"}]},
    }


def send(base, key_env, body, timeout=180):
    headers = {"Content-Type": "application/json", "User-Agent": "seekdeploy-labs-probe/1.0"}
    if key_env:
        headers["Authorization"] = "Bearer " + os.environ.get(key_env, "proxy-injected")
    req = urllib.request.Request(base + "/chat/completions", data=json.dumps(body).encode(), headers=headers)
    t0 = time.time()
    try:
        r = urllib.request.urlopen(req, timeout=timeout)
        status, hdrs = r.status, r.headers
    except urllib.error.HTTPError as e:
        r, status, hdrs = e, e.code, e.headers
    if body.get("stream") and status == 200:
        lines = [ln.decode("utf-8", "replace").rstrip("\r\n") for ln in r]
        raw = {"sse_lines": lines}
    else:
        text = r.read().decode("utf-8", "replace")
        try:
            raw = {"json": json.loads(text)}
        except json.JSONDecodeError:
            raw = {"text": text}
    return {
        "status": status,
        "headers": {k: v for k, v in hdrs.items() if k.lower() in KEEP_HEADERS},
        "elapsed_s": round(time.time() - t0, 2),
        **raw,
    }


def scrub(res):
    """Drop account identifiers some providers echo back (OpenRouter error bodies carry a user_id)."""
    j = res.get("json")
    if isinstance(j, dict) and "user_id" in j:
        j["user_id"] = "[removed]"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True, choices=TARGETS)
    ap.add_argument("--model", default="")
    ap.add_argument("--errors-only", action="store_true")
    ap.add_argument("--only", nargs="*", help="run only these test names")
    ap.add_argument("--out", default="results")
    ap.add_argument("--extra", default="", help="JSON merged into every request body, e.g. OpenRouter provider settings")
    ap.add_argument("--suffix", default="", help="appended to each test name in the output file")
    ap.add_argument("--delay", type=float, default=0, help="seconds to wait between requests")
    a = ap.parse_args()
    base, key_env = TARGETS[a.target]
    suite = error_tests(a.model or "placeholder") if a.errors_only else tests(a.model)
    if a.only:
        suite = {k: v for k, v in suite.items() if k in a.only}
    folder = "_errors" if a.errors_only else re.sub(r"[^A-Za-z0-9._-]", "_", a.model)
    outdir = pathlib.Path(a.out, a.target, folder)
    outdir.mkdir(parents=True, exist_ok=True)
    if a.extra:
        suite = {k + a.suffix: {**v, **json.loads(a.extra)} for k, v in suite.items()}
    for i, (name, body) in enumerate(suite.items()):
        if i and a.delay:
            time.sleep(a.delay)
        stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        res = send(base, key_env, body)
        scrub(res)
        rec = {"target": a.target, "model": body["model"], "test": name, "sent_at": stamp, "request": body, "response": res}
        (outdir / f"{name}.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False))
        print(f"{stamp} {a.target} {body['model']} {name}: HTTP {res['status']} in {res['elapsed_s']}s")


if __name__ == "__main__":
    main()
