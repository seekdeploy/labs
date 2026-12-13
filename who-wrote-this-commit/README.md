# who-wrote-this-commit

A scripted demo repository that shows what git actually records about who
wrote a commit, for the SeekDeploy article "Who wrote this commit?".

Run it (needs git and ssh-keygen; everything happens in the directory you pass):

    ./harness/demo.sh /tmp/wwtc-demo

It creates a throwaway repo with fictional identities (`example.com`,
`example.invalid`) and a fresh SSH signing key, then prints eight steps:
trailers, author vs committer, `git log` trailer extraction, blame, signature
status, a squash merge, and rebase/cherry-pick. `data/run-output.txt` is the
output of the run used in the article.
