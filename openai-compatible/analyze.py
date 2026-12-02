#!/usr/bin/env python3
"""Check every saved response in results/ against what OpenAI's Chat Completions reference documents,
and write findings.csv (one row per check) and findings.md (a readable table).

Usage: python3 analyze.py [--results results]

A check is "info" (model behaviour, recorded but not an API verdict), "ok", "DIFF" (works, but differs from OpenAI's documented shape in a way client code can
trip on), "FAIL" (the feature did not do what the request asked) or "n/a" (request errored, so the
check could not run). Each row carries the evidence, so every claim in the article can be traced.
"""
import argparse
import csv
import glob
import json
import os

FINISH = {"stop", "length", "tool_calls", "content_filter", "function_call"}
CHAT_KEYS = {"id", "object", "created", "model", "choices", "usage", "system_fingerprint", "service_tier"}
USAGE_KEYS = {"prompt_tokens", "completion_tokens", "total_tokens", "prompt_tokens_details",
              "completion_tokens_details"}
MSG_KEYS = {"role", "content", "refusal", "tool_calls", "annotations", "audio", "function_call"}


def rows_for(rec):
    t, name, res = rec["target"], rec["test"], rec["response"]
    test = name.split("__")[0]  # "json_schema__reqparams" is checked like "json_schema"
    out = []

    def add(check, verdict, evidence):
        out.append({"target": t, "model": rec["model"], "test": name, "check": check, "verdict": verdict,
                    "evidence": str(evidence)[:300]})

    status = res["status"]
    if test.startswith("err_"):
        body = res.get("json")
        add("http_status", "ok" if status in (400, 404, 422) else "DIFF", status)
        err = body.get("error") if isinstance(body, dict) else None
        if isinstance(err, dict):
            add("error_message_is_string", "ok" if isinstance(err.get("message"), str) else "DIFF", err.get("message"))
            add("error_type_field", "ok" if "type" in err else "DIFF", f"type={err.get('type')!r}")
            add("error_code_type", "ok" if err.get("code") is None or isinstance(err.get("code"), str) else "DIFF",
                f"code={err.get('code')!r} ({type(err.get('code')).__name__})")
        else:
            add("error_object_shape", "DIFF", json.dumps(body)[:200] if body else res.get("text", "")[:200])
        return out

    if status != 200:
        err = (res.get("json") or {}).get("error", {}) if isinstance(res.get("json"), dict) else {}
        add("request_succeeded", "n/a", f"HTTP {status}: {err.get('message') or res.get('text', '')[:120]}"
            f"{' / ' + str(err.get('metadata', {}).get('provider_error_code')) if isinstance(err, dict) and err.get('metadata') else ''}")
        return out

    if test == "stream_tools":
        data = [ln[5:].strip() for ln in res["sse_lines"] if ln.startswith("data:")]
        chunks = [json.loads(d) for d in data if d != "[DONE]"]
        deltas = [tc for c in chunks if c.get("choices") for tc in (c["choices"][0].get("delta") or {}).get("tool_calls") or []]
        add("tool_call_deltas", "ok" if deltas else "FAIL", f"{len(deltas)} tool_call delta(s) in {len(chunks)} chunks")
        if deltas:
            add("deltas_have_index", "ok" if all("index" in d for d in deltas) else "DIFF",
                [d.get("index") for d in deltas][:8])
            first = deltas[0]
            add("first_delta_has_id_and_name", "ok" if first.get("id") and (first.get("function") or {}).get("name") else "DIFF",
                json.dumps(first)[:200])
            ids = {d.get("id") for d in deltas if d.get("id")}
            add("id_sent_once", "ok" if sum(1 for d in deltas if d.get("id")) == 1 else "DIFF",
                f"{sum(1 for d in deltas if d.get('id'))} deltas carry an id, {len(ids)} distinct")
            args = "".join((d.get("function") or {}).get("arguments") or "" for d in deltas)
            try:
                parsed = json.loads(args)
                add("assembled_arguments_parse", "ok", f"{len(deltas)} delta(s) -> valid JSON")
                add("arguments_values", "info", parsed)  # what the model chose is model behaviour
            except ValueError:
                add("assembled_arguments_parse", "FAIL", repr(args)[:200])
        fins = [c["choices"][0].get("finish_reason") for c in chunks if c.get("choices") and c["choices"][0].get("finish_reason")]
        add("stream_finish_reason", "ok" if fins[-1:] == ["tool_calls"] else "DIFF", fins)
        return out

    if test == "stream":
        lines = [ln for ln in res["sse_lines"] if ln]
        comments = [ln for ln in lines if ln.startswith(":")]
        data = [ln[5:].strip() for ln in lines if ln.startswith("data:")]
        add("content_type_event_stream", "ok" if "text/event-stream" in res["headers"].get("Content-Type",
            res["headers"].get("content-type", "")) else "DIFF", res["headers"])
        add("ends_with_DONE", "ok" if data and data[-1] == "[DONE]" else "DIFF", data[-1:] if data else "no data")
        if comments:
            add("sse_comment_lines", "DIFF", f"{len(comments)} comment line(s), e.g. {comments[0]!r}")
        chunks = [json.loads(d) for d in data if d != "[DONE]"]
        objs = {c.get("object") for c in chunks}
        add("chunk_object", "ok" if objs == {"chat.completion.chunk"} else "DIFF", objs)
        finishes = [c["choices"][0].get("finish_reason") for c in chunks if c.get("choices")
                    and c["choices"][0].get("finish_reason")]
        add("finish_reason_once", "ok" if len(finishes) == 1 else "DIFF", f"{len(finishes)} chunks carry finish_reason: {finishes}")
        usage_chunks = [c for c in chunks if c.get("usage")]
        if not usage_chunks:
            add("usage_with_include_usage", "FAIL", "stream_options.include_usage=true but no chunk has usage")
        else:
            last = usage_chunks[-1]
            add("usage_with_include_usage", "ok" if last.get("choices") == [] else "DIFF",
                f"usage chunk choices={json.dumps(last.get('choices'))[:120]}")
        text = "".join((c["choices"][0].get("delta") or {}).get("content") or "" for c in chunks if c.get("choices"))
        add("assembled_text", "info", repr(text))  # model behaviour, not an API difference
        extra = sorted({k for c in chunks for k in c} - CHAT_KEYS)
        if extra:
            add("extra_chunk_fields", "DIFF", extra)
        return out

    body = res["json"]
    ch = body["choices"][0]
    msg = ch["message"]
    extra_top = sorted(set(body) - CHAT_KEYS)
    extra_msg = sorted(set(msg) - MSG_KEYS)
    u = body.get("usage") or {}
    if test == "basic":
        add("object", "ok" if body.get("object") == "chat.completion" else "DIFF", body.get("object"))
        add("model_echo", "ok" if body.get("model") == rec["request"]["model"] else "DIFF",
            f"sent {rec['request']['model']!r}, got {body.get('model')!r}")
        add("usage_present", "ok" if {"prompt_tokens", "completion_tokens", "total_tokens"} <= set(u) else "FAIL", sorted(u))
        if u:
            add("usage_total_adds_up", "ok" if u.get("total_tokens") == u.get("prompt_tokens", 0) + u.get("completion_tokens", 0)
                else "DIFF", u)
            if set(u) - USAGE_KEYS:
                add("extra_usage_fields", "DIFF", sorted(set(u) - USAGE_KEYS))
        add("content_answers", "info", repr(msg.get("content"))[:120])  # model behaviour
        rt = (u.get("completion_tokens_details") or {}).get("reasoning_tokens")
        if rt:
            add("reasoning_tokens", "info", f"{rt} of {u.get('completion_tokens')} completion tokens were reasoning")
        if extra_top:
            add("extra_top_level_fields", "DIFF", extra_top)
        if extra_msg:
            add("extra_message_fields", "DIFF", extra_msg)
        add("finish_reason_valid", "ok" if ch.get("finish_reason") in FINISH else "DIFF", ch.get("finish_reason"))
    elif test == "tools":
        calls = msg.get("tool_calls") or []
        add("tool_call_returned", "ok" if calls else "FAIL",
            f"{len(calls)} call(s); content={repr(msg.get('content'))[:120]}")
        add("finish_reason_tool_calls", "ok" if ch.get("finish_reason") == "tool_calls" else "DIFF", ch.get("finish_reason"))
        add("content_null_with_tool_calls", "ok" if msg.get("content") is None else "info", repr(msg.get("content"))[:80])
        if calls:
            c = calls[0]
            add("call_id_present", "ok" if c.get("id") else "DIFF", c.get("id"))
            args = c.get("function", {}).get("arguments")
            add("arguments_is_json_string", "ok" if isinstance(args, str) else "DIFF", type(args).__name__)
            try:
                a = json.loads(args) if isinstance(args, str) else args
                add("arguments_parse", "ok", "valid JSON")
                add("arguments_values", "info", a)  # model behaviour
            except (TypeError, ValueError) as e:
                add("arguments_parse", "FAIL", f"{e}: {args!r}"[:200])
    elif test in ("json_object", "json_schema"):
        content = msg.get("content") or ""
        try:
            obj = json.loads(content)
            add("content_is_json", "ok", content[:120])
            if test == "json_schema":
                req = {"city", "country", "population_millions"}
                good = isinstance(obj, dict) and set(obj) == req and isinstance(obj.get("population_millions"), (int, float))
                add("matches_strict_schema", "ok" if good else "FAIL", obj)
        except ValueError:
            add("content_is_json", "FAIL", content[:160])
        add("finish_reason", "ok" if ch.get("finish_reason") == "stop" else "DIFF", ch.get("finish_reason"))
        rt = (u.get("completion_tokens_details") or {}).get("reasoning_tokens")
        if rt and not content:
            add("reasoning_used_all_tokens", "FAIL", f"max_tokens={rec['request'].get('max_tokens')}, reasoning_tokens={rt}, content empty")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="results")
    a = ap.parse_args()
    rows = []
    for f in sorted(glob.glob(os.path.join(a.results, "*", "*", "*.json"))):
        rows += rows_for(json.load(open(f)))
    with open("findings.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with open("findings.md", "w") as fh:
        fh.write("| Target | Model | Test | Check | Verdict | Evidence |\n|---|---|---|---|---|---|\n")
        for r in rows:
            ev = r["evidence"].replace("|", "\\|").replace("\n", " ")
            fh.write(f"| {r['target']} | {r['model']} | {r['test']} | {r['check']} | {r['verdict']} | {ev} |\n")
    bad = [r for r in rows if r["verdict"] in ("DIFF", "FAIL")]
    print(f"{len(rows)} checks, {len(bad)} DIFF/FAIL, {sum(r['verdict'] == 'n/a' for r in rows)} n/a")
    for r in bad:
        print(f"{r['verdict']:4} {r['target']:10} {r['model'][:32]:32} {r['test']:11} {r['check']}: {r['evidence'][:110]}")


if __name__ == "__main__":
    main()
