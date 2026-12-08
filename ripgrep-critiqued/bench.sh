#!/usr/bin/env bash
# Re-run the two Linux-kernel comparisons from ripgrep's README with hyperfine.
# usage: bench.sh <linux tree> <label>   (RG and HYPERFINE may point at binaries)
set -euo pipefail
RG="${RG:-rg}"; HF="${HYPERFINE:-hyperfine}"; TREE="$1"; LABEL="$2"
cd "$TREE"
P='[A-Z]+_SUSPEND'
echo "== line counts ($LABEL)"
printf '%-34s %s\n' "rg -n -w"                "$($RG -n -w "$P" . < /dev/null | wc -l)"
printf '%-34s %s\n' "git grep -P -n -w"       "$(git grep -P -n -w "$P" | wc -l)"
printf '%-34s %s\n' "LC_ALL=C git grep -E -n -w" "$(LC_ALL=C git grep -E -n -w "$P" | wc -l)"
printf '%-34s %s\n' "LC_ALL=C.UTF-8 git grep -E -n -w" "$(LC_ALL=C.UTF-8 git grep -E -n -w "$P" | wc -l)"
printf '%-34s %s\n' "grep -E -r -n -w (everything)" "$(grep -E -r -n -w "$P" . | wc -l)"
printf '%-34s %s\n' "rg -uuu -tc -n -w"       "$($RG -uuu -tc -n -w "$P" . < /dev/null | wc -l)"
printf '%-34s %s\n' "grep -E -r --include *.c *.h" "$(grep -E -r -n --include='*.c' --include='*.h' -w "$P" . | wc -l)"
echo
echo "== benchmark 1: default behaviour ($LABEL)"
"$HF" --shell=default --warmup 3 --runs 10 --style basic --export-json "$OLDPWD/logs/bench1-$LABEL.json" \
  -n "rg" "$RG -n -w '$P' . < /dev/null" \
  -n "git grep -P" "git grep -P -n -w '$P'" \
  -n "git grep -E (C locale)" "LC_ALL=C git grep -E -n -w '$P'" \
  -n "git grep -E (UTF-8 locale)" "LC_ALL=C.UTF-8 git grep -E -n -w '$P'" \
  -n "GNU grep -r (no filtering)" "grep -E -r -n -w '$P' ."
echo
echo "== benchmark 2: same files for every tool, only .c and .h ($LABEL)"
"$HF" --shell=default --warmup 3 --runs 10 --style basic --export-json "$OLDPWD/logs/bench2-$LABEL.json" \
  -n "rg -uuu -tc" "$RG -uuu -tc -n -w '$P' . < /dev/null" \
  -n "GNU grep --include" "grep -E -r -n --include='*.c' --include='*.h' -w '$P' ."
