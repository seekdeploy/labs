#!/usr/bin/env bash
# How much of ripgrep's lead is parallelism? Same files as benchmark 2.
set -euo pipefail
RG="${RG:-rg}"; HF="${HYPERFINE:-hyperfine}"; TREE="$1"; LABEL="$2"
cd "$TREE"; P='[A-Z]+_SUSPEND'
"$HF" --shell=default --warmup 3 --runs 10 --style basic --export-json "$OLDPWD/logs/bench3-$LABEL.json" \
  -n "rg -uuu -tc (4 threads)" "$RG -uuu -tc -n -w '$P' . < /dev/null" \
  -n "rg -uuu -tc -j1" "$RG -j1 -uuu -tc -n -w '$P' . < /dev/null" \
  -n "rg -uuu -tc --sort path" "$RG --sort path -uuu -tc -n -w '$P' . < /dev/null" \
  -n "GNU grep --include" "grep -E -r -n --include='*.c' --include='*.h' -w '$P' ."
