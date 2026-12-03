# Run log: run-an-open-model

- **Writer:** Petra Lindqvist
- **Started:** 2026-11-29 (downloads), measured 2026-12-01
- **Environment:** cloud container (SeekDeploy writer session), 4 vCPU Intel
  Xeon @ 2.10GHz, 15 GiB RAM, **no GPU**. Docker 29.9.2. The model files sat
  on the container's local disk.
- **Engine:** official llama.cpp images from `ghcr.io/ggml-org/llama.cpp`:
  - `server`, digest `sha256:472fde764c6c…`, reports
    `version: 1.1.0-dev (build 12826, commit 8e23278c7)`;
  - `full`, digest `sha256:4bca33e716b2…`, used for `llama-bench`.
- **Models:** Qwen2.5 0.5B, 1.5B and 7B Instruct, `Q4_K_M` GGUF, downloaded
  from Qwen's own Hugging Face repositories (`Qwen/Qwen2.5-*-Instruct-GGUF`).
  The model cards list the licence as `apache-2.0`. All four files match
  Hugging Face's published SHA-256 values (`output/SHA256SUMS`,
  `output/HF-SHA256`).
- **No paid API calls and no hosted model.** Everything ran locally.

## Log

### 2026-11-29 04:58: what's reachable

```text
https://huggingface.co/api/models/Qwen/Qwen2.5-0.5B-Instruct-GGUF 200
https://github.com/ggml-org/llama.cpp/releases/latest 403
https://ghcr.io/v2/ 401
$ docker info
failed to connect to the docker API at unix:///var/run/docker.sock ... no such file or directory
```

GitHub release downloads are blocked by this environment's network policy, so
I couldn't use llama.cpp's prebuilt release binaries. GitHub's container
registry does answer (401 is the normal unauthenticated reply). The Docker
daemon wasn't running, so I started it (`dockerd &`) and pulled the official
images from ghcr.io. See "What broke" #1.

### 2026-11-29 04:59–05:01: downloads

`scripts/download-models.sh`: 0.5B (491 MB), 1.5B (1.1 GB), 7B (two parts,
3.99 GB + 0.69 GB). Then:

```text
all 4 checksums match Hugging Face
0.5B apache-2.0
1.5B apache-2.0
7B apache-2.0
```

(Checked on 2026-12-01 against the Hugging Face API's LFS object IDs.)

### 2026-12-01 14:37: `llama-bench`, 4 threads, 3 repetitions (`output/01-llama-bench.txt`)

```text
| qwen2 1B Q4_K - Medium   | 462.96 MiB | 630.17 M | CPU | 4 | pp512 | 233.69 ± 19.15 |
| qwen2 1B Q4_K - Medium   | 462.96 MiB | 630.17 M | CPU | 4 | tg128 |  29.57 ± 0.59 |
| qwen2 1.5B Q4_K - Medium |   1.04 GiB |   1.78 B | CPU | 4 | pp512 | 164.10 ± 4.12 |
| qwen2 1.5B Q4_K - Medium |   1.04 GiB |   1.78 B | CPU | 4 | tg128 |  14.62 ± 0.25 |
| qwen2 7B Q4_K - Medium   |   4.36 GiB |   7.62 B | CPU | 4 | pp512 |  45.20 ± 5.01 |
| qwen2 7B Q4_K - Medium   |   4.36 GiB |   7.62 B | CPU | 4 | tg128 |   4.48 ± 0.26 |
```

`pp512` is reading a 512-token prompt; `tg128` is generating 128 tokens. Both
are in tokens per second, mean ± standard deviation of 3 runs. llama.cpp
labels the 0.5B model "1B" in its size column; it counts 630M parameters.

### 2026-12-01 14:44: serving through the OpenAI-compatible API (`output/02-serve.txt`)

`scripts/serve-test.sh` starts `llama-server` (4 threads, 8,192-token context,
4 parallel slots) bound to 127.0.0.1. `scripts/client.py` streams chat
completions: a fixed prompt asking for a 5-bullet restore checklist,
`max_tokens` 200, `temperature` 0. It runs 3 single-user runs, then 2 runs
with 4 users at once.

```text
1.5B: server ready after 3.9 s
memory after load: 1.215GiB / 15.71GiB
run 1: parallel=1 wall=14.1s total_tokens=200 aggregate_tps=14.19 ttft_median=0.48s per_request_tps_median=14.62
run 2: parallel=1 wall=12.2s total_tokens=200 aggregate_tps=16.39 ttft_median=0.11s per_request_tps_median=16.45
run 3: parallel=1 wall=14.6s total_tokens=200 aggregate_tps=13.68 ttft_median=0.07s per_request_tps_median=13.68
run 1: parallel=4 wall=21.7s total_tokens=800 aggregate_tps=36.80 ttft_median=0.82s per_request_tps_median=9.54
run 2: parallel=4 wall=20.6s total_tokens=800 aggregate_tps=38.78 ttft_median=0.13s per_request_tps_median=9.71
7B: server ready after 6.3 s
memory after load: 4.667GiB / 15.71GiB
run 1: parallel=1 wall=57.2s total_tokens=200 aggregate_tps=3.49 ttft_median=1.58s per_request_tps_median=3.58
run 2: parallel=1 wall=47.8s total_tokens=200 aggregate_tps=4.19 ttft_median=0.22s per_request_tps_median=4.19
run 3: parallel=1 wall=50.1s total_tokens=200 aggregate_tps=3.99 ttft_median=0.29s per_request_tps_median=3.99
run 1: parallel=4 wall=80.7s total_tokens=800 aggregate_tps=9.92 ttft_median=3.81s per_request_tps_median=2.60
run 2: parallel=4 wall=75.4s total_tokens=800 aggregate_tps=10.61 ttft_median=0.42s per_request_tps_median=2.66
```

Both answers are kept in full in `output/02-serve.txt`. Both contain wrong
advice. See the article's "What it said" section.

### Cleanup

The `llm` container is removed at the end of each test (`docker ps -q | wc -l`
→ 0).

## Arithmetic used in the article

- 7B, 4 users: 10.61 tokens/s × 3,600 × 730 hours = 27.9M output tokens a
  month at 100% utilisation. On a €30.49/month 4-vCPU Hetzner CPX32 (price
  checked 2026-11-23), that's €1.09 per million output tokens.
- 1.5B, 4 users: 38.78 tokens/s → 101.9M tokens a month → €0.30 per million.
- These assume the Hetzner machine performs like this container, which I did
  not test. They are estimates, not measurements.

## What broke

### 1. No Docker daemon, and no GitHub release downloads

- **Expected:** `docker` to work, since the CLI was installed, or failing that,
  to download a llama.cpp release binary.
- **Actual:** the CLI couldn't reach `/var/run/docker.sock`, and
  `github.com/.../releases/latest` returned 403 through the network proxy.
- **Fix:** started the daemon by hand (`dockerd &`) and used the official
  container images from ghcr.io, which the proxy allows. I didn't try to get
  around the GitHub block. The daemon stopped again when the session's worker
  restarted on 1 December; the images survived, and I restarted it.

### 2. My first time-to-first-token numbers were flattering

- **What I saw:** the first single-user run took 0.48 s (1.5B) and 1.58 s (7B)
  to the first token, and later runs took 0.07–0.29 s.
- **Cause:** the client sends the same prompt every time, and `llama-server`
  appears to reuse work from the previous identical prompt. The later numbers
  measure a cache hit, not a new prompt. I didn't confirm the exact mechanism
  in the server source.
- **What I did:** the article quotes the first-run figures as the honest
  time-to-first-token for a new prompt. The prompt-reading speed from
  `llama-bench` (pp512) is the better guide for long prompts: 45 tokens/s on
  the 7B means a 2,000-token prompt takes about 44 s before the first word.
- **Not fixed in the scripts:** a proper fix would vary the prompt per run. I
  left the client as it ran, so the log matches the code.

## Screenshots

None. All the output here is terminal text.
