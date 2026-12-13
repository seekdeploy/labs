#!/usr/bin/env bash
# Demo: what git records about who wrote a commit. Fictional identities only.
set -euo pipefail
WORK=${1:?work dir}; rm -rf "$WORK"; mkdir -p "$WORK"; cd "$WORK"
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
step(){ echo; echo "### $*"; }
run(){ echo "\$ $*"; eval "$@"; }

step "1. Setup: a repo, an SSH signing key for the human, and an allowed_signers file"
git init -q -b main repo && cd repo
git config user.name "Ada Human"; git config user.email "ada@example.com"
ssh-keygen -q -t ed25519 -N "" -C "ada@example.com" -f ../ada_key
echo "ada@example.com $(cat ../ada_key.pub)" > ../allowed_signers
git config gpg.format ssh; git config user.signingkey ../ada_key.pub
git config gpg.ssh.allowedSignersFile ../allowed_signers
printf 'def add(a, b):\n    return a + b\n' > calc.py
git add calc.py; git commit -q -S -m "Add calc.add"

step "2. An agent-written change, committed by the human, with trailers via --trailer"
printf 'def add(a, b):\n    return a + b\n\ndef mul(a, b):\n    return a * b\n' > calc.py
git add calc.py
run git commit -q -S -m '"Add calc.mul"' --trailer '"Co-authored-by: Example Agent <agent@example.invalid>"' --trailer '"Assisted-by: example-agent 1.0"'
run git log -1 --format=%B

step "3. Same change shape, but the agent is the author and the human only commits"
printf '\ndef sub(a, b):\n    return a - b\n' >> calc.py; git add calc.py
run git commit -q -S --author='"Example Agent <agent@example.invalid>"' -m '"Add calc.sub"'
run "git log --format='%h author=%an <%ae> committer=%cn <%ce>' -3"

step "4. What git log can extract from trailers"
run "git log --format='%h %s | co-authors: %(trailers:key=Co-authored-by,valueonly,separator=%x2C )' -3"
run "git log -1 HEAD~1 --format=%B | git interpret-trailers --parse"

step "5. What blame shows: the author field only"
run git blame -s calc.py
run "git blame --porcelain -L 4,5 calc.py | grep -E '^(author|committer) '"

step "6. Signatures: valid, and they name the signer, not the writer"
run "git log --format='%h G=%G? signer=%GS author=%an' -3"

step "7. Squash merge of a branch with a trailer-bearing commit"
git checkout -q -b feature
printf '\ndef div(a, b):\n    return a / b\n' >> calc.py; git add calc.py
git commit -q -m "Add calc.div" --trailer "Co-authored-by: Example Agent <agent@example.invalid>"
printf '\n# end\n' >> calc.py; git add calc.py; git commit -q -m "Tidy calc.py"
git checkout -q main
run git merge -q --squash feature
run "git commit -q --no-edit"
run "git log -1 --format=%B | sed -n '1,20p'"
run "git log -1 --format=%B | git interpret-trailers --parse; echo '(end of parsed trailers)'"
run "git log -1 --format='co-authors: [%(trailers:key=Co-authored-by,valueonly)]'"

step "8. Rebase and cherry-pick keep author and trailers, but drop the signature"
git checkout -q -b topic main
echo "agent notes" > NOTES.md; git add NOTES.md
git commit -q -S -m "Add notes" --trailer "Co-authored-by: Example Agent <agent@example.invalid>"
run "git log -1 --format='before: %h G=%G? signer=%GS author=%an | %(trailers:key=Co-authored-by,valueonly)'"
git checkout -q main; echo "readme" > README.md; git add README.md; git commit -q -S -m "Add README"
git checkout -q topic; git rebase -q main
run "git log -1 --format='after rebase: %h G=%G? author=%an | %(trailers:key=Co-authored-by,valueonly)'"
git checkout -q -b picked main; git cherry-pick topic >/dev/null
run "git log -1 --format='after cherry-pick: %h G=%G? author=%an | %(trailers:key=Co-authored-by,valueonly)'"
git checkout -q -b resigned main; git cherry-pick -S topic >/dev/null
run "git log -1 --format='cherry-pick -S: %h G=%G? signer=%GS author=%an | %(trailers:key=Co-authored-by,valueonly)'"
