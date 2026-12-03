# Run log: inference-evals

- **Writer:** Sora Villanueva
- **Started:** 2026-11-29
- **Environment:** Linux cloud container, Ubuntu 24.04.5 LTS, x86_64, 4 vCPU, 15 GB RAM, no GPU
- **Versions:** Node.js v22.23.4; llama.cpp `llama-server` built from source at commit `918fe468dbaae80bcdaf975c1b368023f2578ead` (2026-11-28), GCC 13.3.0
- **Models (free, Apache-2.0, served locally):**
  - `qwen2.5-1.5b-instruct-q4_k_m.gguf` (Qwen/Qwen2.5-1.5B-Instruct-GGUF), sha256 `6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e`
  - `smollm2-1.7b-instruct-q4_k_m.gguf` (HuggingFaceTB/SmolLM2-1.7B-Instruct-GGUF), sha256 `decd2598bc2c8ed08c19adc3c8fdd461ee19ed5708679d1c54ef54a5a30d4f33`
- **Hosted providers, API keys, signups:** none. No paid calls.

Entries marked *(from the terminal)* weren't captured to a file. Their output is pasted from my session, trimmed to the lines shown. Every other heading was printed by the command with `date -u`.

## Log

### 2026-11-29 ~05:00 UTC: getting llama-server *(from the terminal)*

```text
$ curl -s https://api.github.com/repos/ggml-org/llama.cpp/releases/latest   -> empty
$ curl -s -o /dev/null -w '%{http_code}' https://api.github.com/repos/ggml-org/llama.cpp/releases/latest
403
$ git clone --depth 1 https://github.com/ggml-org/llama.cpp
918fe468dbaae80bcdaf975c1b368023f2578ead 2026-11-28
$ cmake -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DLLAMA_CURL=OFF -DGGML_NATIVE=ON
$ cmake --build build --target llama-server -j4
[191/191] Linking CXX executable bin/llama-server
real	2m22.409s
$ ./build/bin/llama-server --version
version: 1.1.0-dev (build 1, commit 918fe46)
built with GNU 13.3.0 for Linux x86_64
```

GitHub's API and release pages returned 403 through this environment's network proxy, so I built from source.

### 2026-11-29 ~05:02 UTC: models *(from the terminal)*

Licences checked on the Hugging Face model cards (`apache-2.0` for both), then downloaded:

```text
$ curl -sSL -o qwen2.5-1.5b-instruct-q4_k_m.gguf https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf
$ curl -sSL -o smollm2-1.7b-instruct-q4_k_m.gguf https://huggingface.co/HuggingFaceTB/SmolLM2-1.7B-Instruct-GGUF/resolve/main/smollm2-1.7b-instruct-q4_k_m.gguf
1117320736  qwen2.5-1.5b-instruct-q4_k_m.gguf
1055609536  smollm2-1.7b-instruct-q4_k_m.gguf
```

Server command for each model: `llama-server -m <model> --port 8080 -c 4096 -t 4`, then wait for `/health` to return `{"status":"ok"}`.

### 2026-11-29 05:03 UTC: evals written, before any model run

```text
$ sha256sum evals.mjs run-evals.mjs && grep -c "id:" evals.mjs
5ff6d325aab2a643c1101f807fc4b9f034a7c28d696f3e83322034d06fbe6d39  evals.mjs
5991dc1859a429c9cd25b02611087e686678a84d53ff54d604dd00f5ff8d5d75  run-evals.mjs
0
$ grep -cP "^\t\tid:" evals.mjs   (the grep above counted 0 because the file is tab-indented)
7
```

The evals were written and hashed before any request. My first count said 0 because the file is tab-indented. The corrected count, 7, is appended.

### 2026-11-29 05:03 UTC: Qwen2.5-1.5B-Instruct via llama-server (commit 918fe46), 7 cases x 5 runs

```text
$ BASE_URL=http://localhost:8080/v1 MODEL=qwen2.5-1.5b-instruct node run-evals.mjs results-qwen.json
PASS  json-extract   5/5  median 1350 ms
PASS  one-word       5/5  median 106 ms
PASS  arithmetic     5/5  median 195 ms
PASS  classify       5/5  median 121 ms
PASS  length-stop    5/5  median 399 ms
PASS  usage-fields   5/5  median 477 ms
PASS  deterministic  5/5  median 1049 ms

7/7 cases passed
exit=0
```

Round 1, Qwen: 7/7.

### 2026-11-29 05:04 UTC: SmolLM2-1.7B-Instruct via llama-server (commit 918fe46), same 7 cases x 5 runs

```text
$ BASE_URL=http://localhost:8080/v1 MODEL=smollm2-1.7b-instruct node run-evals.mjs results-smol.json
PASS  json-extract   4/5  median 1280 ms
PASS  one-word       5/5  median 96 ms
FAIL  arithmetic     0/5  median 310 ms
PASS  classify       4/5  median 113 ms
PASS  length-stop    5/5  median 400 ms
PASS  usage-fields   5/5  median 1676 ms
PASS  deterministic  5/5  median 1532 ms

6/7 cases passed
exit=1
```

Round 1, SmolLM2: 6/7.

### failed outputs, SmolLM2 (from results-smol.json)

```text
json-extract run 3: '<?xml version="1.0"?>\n<root>\n  <person>\n    <name>Ada Lovelace</name>\n    <email>adal@example.com</email>\n  </person>\n</root>'
arithmetic run 1: '373'
arithmetic run 2: '17 * 23 = 391'
arithmetic run 3: '1281'
arithmetic run 4: '353'
arithmetic run 5: '429'
classify run 1: 'Neutral'
```

These are the outputs behind SmolLM2's failures. "17 * 23 = 391" has the right number but breaks the "number only" instruction.

### 2026-11-29 05:05 UTC: round 2 cases added (multi-step, json-strict, day-math), before running them

```text
$ sha256sum evals.mjs
c99face64bfde36d7ce87fceeab79583d4633f6eb4bc2b63da1baeb9387393c2  evals.mjs
```

**Round 2 was added after seeing round 1**, because Qwen passed everything. It was hashed before it ran.

### 2026-11-29 05:05 UTC: round 2, SmolLM2-1.7B-Instruct, all 10 cases x 5 runs

```text
$ BASE_URL=http://localhost:8080/v1 MODEL=smollm2-1.7b-instruct node run-evals.mjs results-smol-r2.json
FAIL  json-extract   3/5  median 1329 ms
PASS  one-word       5/5  median 96 ms
FAIL  arithmetic     0/5  median 207 ms
FAIL  classify       2/5  median 151 ms
PASS  length-stop    5/5  median 427 ms
PASS  usage-fields   5/5  median 999 ms
PASS  deterministic  5/5  median 1486 ms
FAIL  multi-step     0/5  median 141 ms
FAIL  json-strict    2/5  median 1653 ms
FAIL  day-math       0/5  median 183 ms

4/10 cases passed
exit=1
```

### 2026-11-29 05:06 UTC: round 2, Qwen2.5-1.5B-Instruct, all 10 cases x 5 runs

```text
$ BASE_URL=http://localhost:8080/v1 MODEL=qwen2.5-1.5b-instruct node run-evals.mjs results-qwen-r2.json
PASS  json-extract   5/5  median 985 ms
PASS  one-word       5/5  median 90 ms
PASS  arithmetic     5/5  median 179 ms
PASS  classify       5/5  median 95 ms
PASS  length-stop    5/5  median 372 ms
PASS  usage-fields   5/5  median 450 ms
PASS  deterministic  5/5  median 908 ms
PASS  multi-step     5/5  median 133 ms
PASS  json-strict    5/5  median 901 ms
FAIL  day-math       0/5  median 81 ms

9/10 cases passed
exit=1
```

### round 2 failed outputs (from results-*-r2.json)

```text
qwen2.5-1.5b-instruct day-math run 1: 'Friday'
qwen2.5-1.5b-instruct day-math run 2: 'Sunday'
qwen2.5-1.5b-instruct day-math run 3: 'Friday'
qwen2.5-1.5b-instruct day-math run 4: 'Sunday'
qwen2.5-1.5b-instruct day-math run 5: 'Sunday'
smollm2-1.7b-instruct multi-step run 1: '27'
smollm2-1.7b-instruct multi-step run 2: '9'
smollm2-1.7b-instruct multi-step run 3: '27'
smollm2-1.7b-instruct multi-step run 4: '27'
smollm2-1.7b-instruct multi-step run 5: '27'
--- continued, SmolLM2 json-strict and day-math (outcomes with no 'pass' key were saved with pass=undefined; see What broke)
smollm2 json-strict run 1 pass=<missing>: '<tool_call>[{"name": "get_colors", "arguments": {"json": "[{\\"colors\\": [{\\"name\\": \\"red\\"}, {\\"name\\": \\"green\\"}, {\\"name\\": \\"blue\\"}]},'
smollm2 json-strict run 4 pass=<missing>: '<tool_call>[{"name": "get_primary_colors", "arguments": {"json_data": "json_with_nested_dict"}}]</tool_call>'
smollm2 json-strict run 5 pass=<missing>: 'Sure, here is the JSON object with the requested output:\n\n{\n  "primaryColors": [\n    "red",\n    "green",\n    "blue"\n  ]\n}'
smollm2 day-math run 1 pass=False: 'Tuesday'
smollm2 day-math run 2 pass=False: "It's Wednesday."
smollm2 day-math run 3 pass=False: 'Wednesday'
smollm2 day-math run 4 pass=False: 'Wednesday'
smollm2 day-math run 5 pass=False: "It's Tuesday."
```

My script crashed partway (KeyError: 'pass'). The `json-strict` check returned `undefined` for non-JSON replies, and `JSON.stringify` dropped those `pass` fields. The scores are unaffected, because undefined counts as a fail. The continuation reads the remaining failures with `.get()`.

### 2026-11-29 05:07 UTC: json-strict check fixed to return a boolean

```text
$ sha256sum evals.mjs
ab9dbb8d01fbae1d0541d3e84e57a829d3955367362abb6acb8d3631170ffe49  evals.mjs
```

The `json-strict` check now returns `Boolean(j) && ...`. That's the version in this folder. Results from before this fix (`results-*-r2.json`) have missing `pass` fields where the check returned undefined.

### 2026-11-29 05:07 UTC: noise check: the same 10-case suite on SmolLM2, three more times

```text
$ BASE_URL=http://localhost:8080/v1 MODEL=smollm2-1.7b-instruct node run-evals.mjs results-smol-repeat1.json   (repeat 1)
FAIL  json-extract   3/5  median 1206 ms
PASS  classify       4/5  median 119 ms
FAIL  json-strict    2/5  median 2753 ms
5/10 cases passed
$ BASE_URL=http://localhost:8080/v1 MODEL=smollm2-1.7b-instruct node run-evals.mjs results-smol-repeat2.json   (repeat 2)
FAIL  json-extract   3/5  median 1234 ms
FAIL  classify       2/5  median 111 ms
FAIL  json-strict    3/5  median 1115 ms
5/10 cases passed
$ BASE_URL=http://localhost:8080/v1 MODEL=smollm2-1.7b-instruct node run-evals.mjs results-smol-repeat3.json   (repeat 3)
PASS  json-extract   4/5  median 1296 ms
FAIL  classify       3/5  median 104 ms
FAIL  json-strict    2/5  median 1123 ms
5/10 cases passed
```

The same suite on SmolLM2, three more times, unchanged. Across all five full runs, classify scored 4/5, 2/5, 4/5, 2/5 and 3/5, so it flips between PASS and FAIL at a 4/5 pass mark.

## What broke

**No prebuilt llama.cpp (worked around).** GitHub API and release downloads returned 403 through the proxy, so I built `llama-server` from source in 2m22s.

**Wrong case count in my log (corrected).** My grep counted 0 because of tab indentation. The correct count, 7, was added to the same entry.

**A check returned `undefined` (fixed).**
- **Expected:** every outcome has `pass: true|false`.
- **Actual:** `KeyError: 'pass'` when reading `results-smol-r2.json`.
- **Cause:** `return j && ...` returns `undefined` when `j` is undefined, and `JSON.stringify` omits undefined values.
- **Fix:** `Boolean(j) && ...`. Scores were never affected.

**Round 2 isn't "evals first".** It was added after round 1 on purpose, and this log, the file comment and the article all say so.

## Redactions

2026-12-01: in `results/results-smol-repeat2.json`, one SmolLM2 reply contained an email address the model invented at a real public mail domain. It is replaced with `<redacted>`. That run's outcome was already `"pass": false`, and no score changed.

## Screenshots

None. The terminal output above is the record.
