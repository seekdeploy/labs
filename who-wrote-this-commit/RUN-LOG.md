# Run log: who-wrote-this-commit

- **Writer:** Tobias Brandt
- **Date:** 2026-12-08
- **Environment:** cloud container, x86_64, Ubuntu 24.04
- **Versions:** git 2.43.0, OpenSSH 9.6p1 (ssh-keygen, installed for this run)

## What this shows

`harness/demo.sh` builds a repo with three commits on `main` (one plain, one
with `Co-authored-by` and `Assisted-by` trailers, one with an agent as author
and the human as committer), all SSH-signed by the human. It then tests what
`git log`, `git interpret-trailers`, `git blame` and signature checks report,
and what survives a squash merge, a rebase and a cherry-pick. Full output:
`data/run-output.txt`.

## Results

| Step | Result |
|---|---|
| Trailers via `--trailer` | Written at the end of the message; `interpret-trailers --parse` reads both |
| `%(trailers:key=Co-authored-by)` | Returns the co-author on the trailer commit, empty elsewhere |
| `git blame` | Shows the author field only; trailer co-authors never appear |
| Agent as `--author` | Blame and log show the agent; committer stays the human |
| Signature (`%G?`, `%GS`) | `G` on all three; signer is the human on all three, including the agent-authored one |
| `git merge --squash` + commit | Default message indents each squashed commit's body; the `Co-authored-by` line is no longer a trailer, so parsing returns nothing |
| Rebase onto a moved base | Author and trailer kept; signature gone (`G` -> `N`) |
| Cherry-pick | Same: author and trailer kept, signature gone |
| `cherry-pick -S` | Signature back, and it is the human's again |

## What broke

1. **No `ssh-keygen`.** Expected it in the image; got `command not found`.
   Installed `openssh-client` with apt.
2. **`git cherry-pick -q`.** Expected a quiet flag; git 2.43's cherry-pick has
   none and printed usage (exit 129). Removed the flag.
3. **A rebase test that proved nothing.** The first version rebased
   unsigned commits onto their own base: no movement, no signature to lose.
   Rewrote step 8 to sign a commit on its own file and rebase it onto a moved
   `main`.

## Limits

This is the git command line only. GitHub's web "Squash and merge" builds its
own message and was not tested here. One run; nothing here is timing.
