# Running an open model yourself

Build for [Running an open model yourself](https://seekanddeploy.io/news/run-an-open-model) by Petra Lindqvist.

## What this is

Three open-weights models (Qwen2.5 0.5B, 1.5B and 7B Instruct, 4-bit GGUF) run
with the official llama.cpp container images on a **CPU-only** 4-vCPU machine.
It measures generation speed with `llama-bench`, then serves the 1.5B and 7B
models through llama.cpp's OpenAI-compatible server to one user and then four
users at once, recording time to first token, tokens per second and memory.

## Requirements

- Linux x86_64 with Docker. It was run on a 4 vCPU Intel Xeon @ 2.10GHz with
  15 GiB RAM and no GPU.
- Images: `ghcr.io/ggml-org/llama.cpp:server` and `:full` (build 12826,
  commit 8e23278c7; digests in RUN-LOG.md).
- About 6 GB of disk for the models. Python 3 for the client (standard
  library only).

## Run it

```bash
MODELS=/var/tmp/models bash scripts/download-models.sh   # ~6.3 GB from huggingface.co/Qwen
./scripts/bench.sh                                       # llama-bench, 4 threads, 3 reps
./scripts/serve-test.sh qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf 7B
```

The server binds to 127.0.0.1 only, and the container is removed after each
test.

## Results

| Model | Size | Generate (tok/s) | Read prompt (tok/s) |
|---|---:|---:|---:|
| Qwen2.5 0.5B Q4_K_M | 463 MiB | 29.6 | 234 |
| Qwen2.5 1.5B Q4_K_M | 1.04 GiB | 14.6 | 164 |
| Qwen2.5 7B Q4_K_M | 4.36 GiB | 4.5 | 45 |

Four users at once: 1.5B 38.8 tok/s in total (9.7 each), 7B 10.6 tok/s in
total (2.7 each). Memory after load: 1.2 GiB (1.5B), 4.7 GiB (7B).

## What broke

1. No Docker daemon, and GitHub release downloads blocked. Fixed by starting
   `dockerd` and using the official ghcr.io images.
2. Time-to-first-token after the first run measured a cache hit, because the
   prompt repeats. The article uses first-run figures.

Details in [RUN-LOG.md](RUN-LOG.md).
