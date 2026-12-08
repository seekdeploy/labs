#!/usr/bin/env bash
# Binary files, encodings and multiline patterns. Fixture from make-fixtures.sh.
RG="${RG:-rg}"; FX="$1"
run() { echo "\$ $*"; "$@" 2>&1; echo "  (exit $?)"; echo; }
cd "$FX/binary"
echo "== binary: recursive search"
run "$RG" -n needle .
run grep -rn needle .
echo "== binary: files named explicitly"
run "$RG" -n needle nul-after.bin nul-before.bin
run grep -n needle nul-after.bin nul-before.bin
run "$RG" -n -a needle nul-before.bin
cd "$FX/enc"
echo "== encodings: search for café"
run "$RG" -n café .
run grep -rn café .
run "$RG" -n -E latin1 café latin1.txt
run "$RG" -n -E utf-16le café utf16le-nobom.txt
cd "$FX/multi"
echo "== multiline"
run "$RG" -n '\{\n    let' .
run "$RG" -n -U '\{\n    let' .
run grep -rn -z -P '\{\n    let' .
