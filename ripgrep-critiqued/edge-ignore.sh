#!/usr/bin/env bash
# Which files does each tool search by default? Fixture from make-fixtures.sh.
RG="${RG:-rg}"; FX="$1"
run() { echo "\$ $*"; ( "$@" 2>&1 | sort ) ; echo "  (exit ${PIPESTATUS[0]})"; echo; }
cd "$FX/ignore"
echo "== inside a git repo"
run "$RG" -l DUMMY_TOKEN_123 .
run "$RG" -l --hidden DUMMY_TOKEN_123 .
run "$RG" -l -uu DUMMY_TOKEN_123 .
run grep -rl DUMMY_TOKEN_123 .
run git grep -l DUMMY_TOKEN_123
run git grep -l --untracked DUMMY_TOKEN_123
run "$RG" -l DUMMY_TOKEN_123 vendor.js
cd "$FX/ignore-nogit"
echo "== same files, no .git directory"
run "$RG" -l DUMMY_TOKEN_123 .
run "$RG" -l --no-require-git DUMMY_TOKEN_123 .
