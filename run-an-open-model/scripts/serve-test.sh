#!/usr/bin/env bash
# serve-test.sh <model-file> <label>: start the official llama.cpp server image on CPU
# (4 threads, 4 slots), run 1-user and 4-user tests, record memory, stop the container.
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd); MODELS=${MODELS:-/var/tmp/models}; m=$1; label=$2; port=8080
docker rm -f llm >/dev/null 2>&1 || true
docker run -d --name llm -p 127.0.0.1:$port:8080 -v "$MODELS:/models:ro" \
  ghcr.io/ggml-org/llama.cpp:server -m "/models/$m" -t 4 -c 8192 -np 4 --host 0.0.0.0 --port 8080 >/dev/null
t0=$(date +%s.%N)
until curl -sf http://127.0.0.1:$port/health >/dev/null; do sleep 0.5; done
printf '%s: server ready after %.1f s\n' "$label" "$(echo "$(date +%s.%N) - $t0" | bc)"
docker stats --no-stream --format 'memory after load: {{.MemUsage}}' llm
python3 "$D/client.py" $port 1 3
python3 "$D/client.py" $port 4 2
docker stats --no-stream --format 'memory after tests: {{.MemUsage}}' llm
docker rm -f llm >/dev/null
