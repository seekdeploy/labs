#!/usr/bin/env bash
# bench.sh: llama-bench (official llama.cpp "full" image) on each model, CPU only.
# pp512 = prompt processing of 512 tokens; tg128 = generating 128 tokens. -r 3 repetitions.
set -euo pipefail
MODELS=${MODELS:-/var/tmp/models}
IMG=ghcr.io/ggml-org/llama.cpp:full
for m in qwen2.5-0.5b-instruct-q4_k_m.gguf qwen2.5-1.5b-instruct-q4_k_m.gguf qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf; do
  echo "=== $m"
  docker run --rm -v "$MODELS:/models:ro" "$IMG" --bench -m "/models/$m" -t 4 -p 512 -n 128 -r 3 -o md
done
