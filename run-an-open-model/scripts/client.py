"""client.py <port> <n_parallel> <runs>: stream chat completions from a local
OpenAI-compatible server and report time to first token and tokens/s per request.
Standard library only. The prompt is fixed; max_tokens 200; temperature 0."""
import json, sys, time, threading, urllib.request, statistics as st
port, par, runs = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
PROMPT = ("Our Postgres database is 40 GB. Write a short checklist (5 bullets) for "
          "testing that last night's pg_dump backup can actually be restored.")
def one(results):
    body = json.dumps({"messages": [{"role": "user", "content": PROMPT}], "max_tokens": 200,
                       "temperature": 0, "stream": True, "stream_options": {"include_usage": True}}).encode()
    req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", body, {"Content-Type": "application/json"})
    t0 = time.time(); first = None; usage = None; text = []
    with urllib.request.urlopen(req, timeout=900) as r:
        for line in r:
            line = line.decode().strip()
            if not line.startswith("data: ") or line == "data: [DONE]": continue
            d = json.loads(line[6:])
            if d.get("usage"): usage = d["usage"]
            for c in d.get("choices", []):
                if c.get("delta", {}).get("content"):
                    if first is None: first = time.time()
                    text.append(c["delta"]["content"])
    t1 = time.time(); n = usage["completion_tokens"] if usage else None
    results.append({"ttft": first - t0, "total": t1 - t0, "tokens": n,
                    "gen_tps": (n - 1) / (t1 - first) if n and n > 1 else None, "text": "".join(text)})
for run in range(1, runs + 1):
    res = []; th = [threading.Thread(target=one, args=(res,)) for _ in range(par)]
    t0 = time.time(); [t.start() for t in th]; [t.join() for t in th]; wall = time.time() - t0
    toks = sum(r["tokens"] for r in res)
    print(f"run {run}: parallel={par} wall={wall:.1f}s total_tokens={toks} aggregate_tps={toks/wall:.2f} "
          f"ttft_median={st.median(r['ttft'] for r in res):.2f}s "
          f"per_request_tps_median={st.median(r['gen_tps'] for r in res):.2f}")
print("--- sample output (last request):"); print(res[-1]["text"][:700])
