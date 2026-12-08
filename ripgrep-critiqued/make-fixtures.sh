#!/usr/bin/env bash
# Build small fixture repos for ripgrep's filtering, binary, encoding and
# multiline behaviour. Every fixture is synthetic; the "token" is a dummy string.
set -euo pipefail
out="$1"; rm -rf "$out"; mkdir -p "$out"; cd "$out"

# 1. Ignore rules
mkdir -p ignore/.github/workflows ignore/build ignore/src
cd ignore
git init -q . && git config user.email fixture@example.invalid && git config user.name fixture
printf 'build/\nlocal.env\nvendor.js\n' > .gitignore
printf 'run: deploy --token DUMMY_TOKEN_123\n' > .github/workflows/ci.yml   # hidden dir, tracked
printf 'DUMMY_TOKEN_123\n' > build/out.txt                                   # ignored, untracked
printf 'API=DUMMY_TOKEN_123\n' > local.env                                   # ignored, untracked
printf 'const t = "DUMMY_TOKEN_123";\n' > vendor.js                          # ignored but force-added
printf 'let t = "DUMMY_TOKEN_123";\n' > src/app.js                           # normal, tracked
printf 'DUMMY_TOKEN_123\n' > src/untracked.txt                               # untracked, not ignored
git add .gitignore .github src/app.js && git add -f vendor.js && git commit -qm fixtures
cd ..
# same files without a .git directory
cp -a ignore ignore-nogit && rm -rf ignore-nogit/.git

# 2. Binary files
mkdir binary
printf 'needle on line one\n\0rest is binary\n' > binary/nul-after.bin
printf 'header\0\nneedle after the NUL\n' > binary/nul-before.bin
printf 'needle in plain text\n' > binary/plain.txt

# 3. Encodings
mkdir enc
printf 'café au lait\n' > enc/utf8.txt
printf 'caf\xe9 au lait\n' > enc/latin1.txt
printf '\xff\xfe' > enc/utf16le-bom.txt; printf 'café au lait\n' | iconv -f UTF-8 -t UTF-16LE >> enc/utf16le-bom.txt
printf 'café au lait\n' | iconv -f UTF-8 -t UTF-16LE > enc/utf16le-nobom.txt

# 4. Multiline
mkdir multi
printf 'fn main() {\n    let x = 1;\n}\n' > multi/a.rs
