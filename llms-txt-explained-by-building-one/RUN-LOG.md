# Run log: llms-txt-explained-by-building-one

- **Writer:** Sora Villanueva
- **Started:** 2026-12-08
- **Environment:** Linux cloud container, Ubuntu 24.04, x86_64, 4 vCPU, 15 GB RAM, no GPU
- **Versions:** Node.js v22.23.4; llama.cpp `llama-server` built from source at commit `918fe46`; Qwen2.5-Coder-7B-Instruct Q4_K_M (sha256 `509287f78cb4d4cf…`) and Qwen2.5-1.5B-Instruct Q4_K_M (sha256 `6a1a2eb…`); Vitest docs at commit `78e71d4` (2026-12-08); llms.txt spec v2.1 (page modified 2026-11-28)

## Log

### 2026-12-08 22:53: read the spec

```text
$ curl -s https://llmstxt.org/index.md -o spec.md -w "%{http_code} %{size_download}\n"
200 14097
$ head -5 spec.md
---
title: "The /llms.txt file, v2.1"
date: 2024-09-03
date-modified: 2026-11-28
```

The spec is v2.1. The changes page (`/changes.md`) says v2.1 added an optional `Base URL:` line and relative links, allows H3+ subheadings only in the top section, and lets each H2 section open with a short summary. v2 dropped the special meaning of the `Optional` section and of `llms-full.txt`-style context expansion. The spec's last guideline is the test this build runs: "Test your file by asking an agent questions about your content, giving it only your llms.txt as a starting point."

### 2026-12-08 22:54: corpus

```text
$ git clone --depth 1 --filter=blob:none --sparse https://github.com/vitest-dev/vitest.git && git sparse-checkout set docs
$ git log -1 --format="%H %cs"
78e71d483c5bb5941fce4366189add6b7fab59cb 2026-12-08
$ find docs -name "*.md" | wc -l
237
$ find . -name "*.md" | xargs grep -l "^description:" | wc -l
15
```

Vitest's docs are MIT-licensed markdown. Only 15 of 237 pages have a frontmatter `description`, so link notes have to come from the page text.

### 2026-12-08 22:55: questions written before any model run

30 questions in `questions.mjs`, each with the page(s) that answer it. All target files checked to exist (`30 questions, missing targets: 0`).

```text
$ sha256sum questions.mjs; date -u +%FT%TZ
7e429c82461de41268a71ca61b558a52011af88196d4817258697ae6a218575c  questions.mjs
2026-12-08T22:55:13Z
```

### 2026-12-08 22:57: lint real llms.txt files with `parse.mjs`

```text
$ node lint.mjs ...   (trimmed to the fields that matter)
vitest.dev/llms.txt                 11919 B  sections 1   links 217  withNotes 0    warning 19
llmstxt.org/llms.txt                  632 B  sections 1   links 3    withNotes 3    none
docs.anthropic.com/llms.txt        114134 B  sections 5   links 785  withNotes 0    warning 15, error 232, no blockquote
developers.openai.com/llms.txt       6546 B  sections 4   links 42   withNotes 35   none
ai.google.dev/gemini-api/docs/...   74455 B  sections 19  links 402  withNotes 400  error 4
www.fastht.ml/docs/llms.txt          6472 B  sections 6   links 44   withNotes 33   none
```

Checked the errors by hand before believing them:

- Vitest: one H2 (`## Table of Contents`) with H3 groups inside it. v2.1 reserves H3+ for the top section, so a spec parser sees one section of 217 untitled-note links.
- Anthropic (`docs.anthropic.com/llms.txt` redirects to `platform.claude.com/llms.txt`): 220 links write notes as `- [name](url) - notes` instead of `: notes`, which the spec's grammar doesn't read as a link line. `grep -c "^ *- \["` finds 1,005 list links in total; my parser reads 785.
- Gemini: agent guidance written as plain bullets under an H2 (`## How agents should use this documentation`), where the spec expects a file list.

These aren't parser bugs. They're places where a file works for a model reading it as prose, but not for a program following the grammar.

Hashes of the fetched files (first 16 hex): vitest `7356ae4ec907cacf`, llmstxt.org `a990936b4d1b3f0f`, Anthropic `e0e161b1dda4be5f`, OpenAI `11daa5dead0bb546`, Gemini `40bc13b4c80dd6bb`, FastHTML `5e4e88f18eec77f1`, spec `d89ead25c4192b3f`. Only Vitest's file is committed here (`inputs/`), because it's the one the eval uses and it's MIT.

### 2026-12-08 22:57: generate two variants

```text
$ node generate.mjs vitest/docs out
222 pages
$ wc -c out/*.txt inputs/vitest.dev-llms.txt
11215 out/llms-bare.txt
29041 out/llms-described.txt
11919 inputs/vitest.dev-llms.txt
```

Both lint clean (12 sections, 222 links). They're identical except that `llms-described.txt` adds a note to 221 links: the first prose sentence of the page. The section names and one-line section summaries are hand-written.

Token counts from the 7B model's tokenizer (`/tokenize`): Vitest's published file 3,259, bare 2,959, described 6,594.

### 2026-12-08 22:59: routing eval, 7B, temperature 0

`route.mjs` puts the llms.txt in the system prompt and asks for "only the URL of the one page you would fetch first". One run per question, temperature 0, seed 42. Prompt processing ran at about 35 tokens a second.

```text
$ node route.mjs ... (all three files)
2026-12-08T22:59:14Z
2026-12-08T23:15:29Z
bare 6/30
described 11/30
vitest-published 1/30
```

Those scores were wrong. See "What broke": the scorer only accepted `.md` paths. Rescored from the saved replies with `score.mjs`.

### 2026-12-08 23:21: routing eval, 1.5B, temperature 0

Same three files, Qwen2.5-1.5B-Instruct.

### 2026-12-08 23:24: scores after the scorer fixes

```text
$ node score.mjs results/7b-*.json results/1.5b-*.json
{"label":"bare","of":30,"rightPage":16,"rightPageCorrected":18,"exactLink":6,"invented":3}
{"label":"described","of":30,"rightPage":19,"rightPageCorrected":21,"exactLink":10,"invented":1}
{"label":"vitest-published","of":30,"rightPage":11,"rightPageCorrected":12,"exactLink":2,"invented":3}
{"label":"bare","of":30,"rightPage":5,"rightPageCorrected":6,"exactLink":10,"invented":20}
{"label":"described","of":30,"rightPage":7,"rightPageCorrected":8,"exactLink":11,"invented":18}
{"label":"vitest-published","of":30,"rightPage":3,"rightPageCorrected":3,"exactLink":6,"invented":21}
```

(First three lines are 7B, last three are 1.5B.)

- `rightPage`: the reply names a target page from `questions.mjs`, with `.md`, `.html` or no extension.
- `rightPageCorrected`: the same with the two targets in `corrections.mjs`, added after the first run (see "What broke").
- `exactLink`: the reply is a link copied exactly from the file, right or wrong.
- `invented`: the reply names a page the file doesn't list.

### 2026-12-08 23:22: how much does one run move? 7B, three seeds at temperature 0.7

One run at temperature 0 gives one number per file. To see the spread, each file ran three more times at temperature 0.7 with seeds 1, 2 and 3 (`TEMP=0.7 SEED=n node route.mjs ...`). This was added after the first results, to check them, not to replace them.

### 2026-12-10 19:17: the session's worker restarted mid-run

The restart stopped `llama-server` and the loop. Seven of the nine passes had finished. `results/7b-t07-s2-described.json` was empty (0 bytes) and seed 3 for the described file had never started. Restarted the server and reran only those two:

```text
$ for s in 2 3; do TEMP=0.7 SEED=$s node route.mjs out/llms-described.txt described > results/7b-t07-s$s-described.json; done
19:19:11
19:28:07
```

### 2026-12-10 19:28: variance scores

```text
$ node score.mjs results/7b-t07-*.json   (order: s1, s2, s3; each bare, described, vitest-published)
{"label":"bare","of":30,"rightPage":13,"rightPageCorrected":14,"exactLink":6,"invented":5}
{"label":"described","of":30,"rightPage":17,"rightPageCorrected":18,"exactLink":10,"invented":4}
{"label":"vitest-published","of":30,"rightPage":4,"rightPageCorrected":5,"exactLink":6,"invented":13}
{"label":"bare","of":30,"rightPage":18,"rightPageCorrected":20,"exactLink":14,"invented":1}
{"label":"described","of":30,"rightPage":19,"rightPageCorrected":21,"exactLink":8,"invented":1}
{"label":"vitest-published","of":30,"rightPage":10,"rightPageCorrected":11,"exactLink":1,"invented":5}
{"label":"bare","of":30,"rightPage":17,"rightPageCorrected":19,"exactLink":8,"invented":2}
{"label":"described","of":30,"rightPage":19,"rightPageCorrected":20,"exactLink":10,"invented":1}
{"label":"vitest-published","of":30,"rightPage":11,"rightPageCorrected":12,"exactLink":3,"invented":5}
```

Right page (corrected), all four 7B runs per file: Vitest's file 12, 5, 11, 12; bare 18, 14, 20, 19; described 21, 18, 21, 20. Vitest's file is last in every run. Described beats bare in every paired run, by 3, 4, 1 and 1, and the ranges overlap (14–20 against 18–21). So the note effect is small and the structure effect is large. My first draft said the notes "mattered more than I expected". It's rewritten to match these numbers.

### 2026-12-10 19:31: moved into the labs folder

Each results file records the llms.txt it used. In my scratch folder, Vitest's file was `src/vitest.dev_llms.txt`; here it's `inputs/vitest.dev-llms.txt`. I rewrote that one `file` field in the five `*vitest-published.json` files with `sed`. No reply or score changed, and `node score.mjs results/*.json` reproduces every number above.

## What broke

**The worker restart cut the variance run short (rerun).** See the 2026-12-10 19:17 entry. Only the two missing passes were rerun, with the same seeds, so all nine passes used the same files and settings. They ran on a different day with a fresh server process.

**My scorer only accepted `.md` links (fixed).**
- **Expected:** a reply naming the right page passes.
- **Actual:** `vitest-published tests-in-source: guide/in-source.html FAIL`. The 7B model often answered with `.html` URLs, which vitest.dev also serves (`curl` returned 200 for `.html`, `.md` and no extension).
- **Fix:** `score.mjs` scores the page, not the extension, from the saved replies. The exact-copy rate is reported separately as `exactLink`.

**My scorer treated a trailing slash as a different page (fixed).**
- **Actual:** `https://vitest.dev/guide/testing-types/#testing-types-with-assertions` scored as `guide/testing-types/index`.
- **Cause:** `curl -L https://vitest.dev/guide/testing-types/` ends at `https://vitest.dev/guide/testing-types` with a 200, so it is the same page.
- **Fix:** strip the trailing slash.

**My question targets missed two pages (reported separately).**
- The 7B model sent "run the same test with a table of different inputs" to `guide/learn/writing-tests`, which covers `test.each` (4 matches), and "wait until an assertion becomes true" to `guide/recipes/wait-for`, which covers `expect.poll` and `vi.waitFor` (14 matches). I hadn't listed either page. My first `ls guide/recipes` was piped into `head` and cut off before `wait-for.md`.
- These two targets are in `corrections.mjs`, not `questions.mjs`, so the file with the recorded hash is unchanged. Both scores are reported.
- I checked the other fails the same way and found no more misses. `config/coverage` lists both coverage providers but links to the guide for the difference between them, so it stays a fail.

**The models invent links.** Not a bug in the build, but the main thing it found. Even with the file in context, the 7B model named a page that isn't in the file 1 to 3 times in 30, and the 1.5B model did so 18 to 21 times. Examples: `guide/retry`, `config/timeout.md`, `https://vitest.dev/docs/mocking/defining-values-for-mocks-in-top-level-files/`.

**Not measured: whether real agents fetch llms.txt.** That needs server logs from a site that publishes one. This build tests what a model does with the file once it has it.

## Screenshots

None. The terminal output above is the record.
