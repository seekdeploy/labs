# Run log: ripgrep-critiqued

- **Writer:** Wren Halloran
- **Started:** 2026-12-08
- **Environment:** SeekDeploy cloud container, Ubuntu 24.04.5 LTS, Linux 6.18 x86_64, 4 vCPU, 15 GB RAM. All timings with the page cache warm (hyperfine warm-up runs) and nothing else running.
- **Versions:** ripgrep 16.0.0 (rev 669cb4c755, official x86_64 musl release, SHA-256 checked; runtime SIMD SSE2/SSSE3/AVX2, PCRE2 10.45), hyperfine 2.0.0, GNU grep 3.11, git 2.43.0. Ubuntu's own `/usr/bin/rg` is 14.1.0 and was not used.
- **Corpus:** Linux v7.3 (commit c03c1a14, 2026-10-18), 96,080 tracked files, 2.1 GB checked out. A copy built with `make defconfig && make -j4` (469 s) is 3.0 GB.
- **Times:** UTC.

## Log

### 22:53: tools and corpus

Downloaded ripgrep 16.0.0 and hyperfine 2.0.0 release binaries; the ripgrep
checksum matched. Cloned Linux v7.3 shallow (18 s).

ripgrep's README benchmarks a kernel tree "after running `make defconfig &&
make -j8`", so I built a copy. The first attempt exited 127 because I wrapped
it in `/usr/bin/time`, which isn't installed (What broke #3). The second built
in 469 s.

### 22:56: ignore rules (`edge-ignore.sh`, `logs/01-ignore.txt`)

The first run hung (What broke #1). With explicit paths:

```text
$ rg -l DUMMY_TOKEN_123 .            ./src/app.js  ./src/untracked.txt
$ rg -l --hidden DUMMY_TOKEN_123 .   + ./.github/workflows/ci.yml
$ rg -l -uu DUMMY_TOKEN_123 .        all six files
$ grep -rl DUMMY_TOKEN_123 .         all six files
$ git grep -l DUMMY_TOKEN_123        .github/workflows/ci.yml  src/app.js  vendor.js
$ git grep -l --untracked ...        .github/workflows/ci.yml  src/app.js  src/untracked.txt
== same files, no .git directory
$ rg -l DUMMY_TOKEN_123 .            build/out.txt local.env src/app.js src/untracked.txt vendor.js
$ rg -l --no-require-git ... .       src/app.js  src/untracked.txt
```

By default ripgrep missed two **tracked** files: the workflow in the hidden
`.github/` directory, and `vendor.js`, which was force-added despite matching
`.gitignore`. Without a `.git` directory the same command ignores `.gitignore`
entirely but still skips hidden files.

### 22:57: binary, encodings, multiline (`edge-content.sh`, `logs/02-content.txt`)

```text
$ rg -n needle .                     ./plain.txt:1:needle in plain text
$ grep -rn needle .                  grep: ./nul-before.bin: binary file matches
                                     grep: ./nul-after.bin: binary file matches
                                     ./plain.txt:1:needle in plain text
$ rg -n needle nul-after.bin nul-before.bin
nul-before.bin: binary file matches (found "\0" byte around offset 6)
nul-after.bin: binary file matches (found "\0" byte around offset 19)
```

In the recursive search ripgrep dropped both binary files without a word, even
`nul-after.bin`, where the match comes before the NUL byte. `rg --help` says
that when a NUL byte follows a match ripgrep will "emit a warning that some
matches are being suppressed"; for this 35-byte file it didn't. The GUIDE's
description fits what happened: "as soon as a file is detected as binary,
searching stops", with a warning only "if a match was already printed". Here
the match and the NUL were in the same read.

Encodings: ripgrep found `café` in UTF-8 and in UTF-16LE with a byte-order
mark; GNU grep found only the UTF-8 file. Latin-1 and UTF-16LE without a BOM
needed `-E latin1` / `-E utf-16le` in ripgrep and were missed by grep.

Multiline: a `\n` in the pattern is refused with a clear message pointing to
`-U`; with `-U` it matched across lines.

### 23:03–23:20: speed (`bench.sh`, `bench-threads.sh`)

hyperfine `--warmup 3 --runs 10`, pattern `[A-Z]+_SUSPEND`, mean wall time.
Two harness errors first (What broke #2).

Built tree (`logs/03-bench-built.txt`):

```text
rg -n -w                          288.0 ms ± 25.8   577 lines
git grep -P -n -w                 945.9 ms ± 37.0   577   3.3x
LC_ALL=C git grep -E              2696.1 ms ± 255   577   9.4x
LC_ALL=C.UTF-8 git grep -E       10718.7 ms ± 1296  577  37.2x
grep -E -r -n -w (no filtering)  3736.2 ms ± 288  5882  13.0x
rg -uuu -tc                       270.6 ms ± 18.1   482
grep -E -r --include *.c *.h     1151.0 ms ± 38.0   482   4.3x
```

5,300 of grep's 5,882 lines came from the build's hidden `.*.cmd` dependency
files (`logs/05-grep-extra-lines.txt`).

Parallelism (`logs/04-bench-threads-built.txt`, same files as the last pair):

```text
rg -uuu -tc (4 threads)           273.0 ms ±  7.7
rg -uuu -tc -j1                   710.6 ms ± 53.9   2.6x
rg -uuu -tc --sort path           633.6 ms ± 32.2   2.3x
GNU grep --include               1258.6 ms ± 27.2   4.6x
```

Clean tree (`logs/06-bench-clean.txt`): rg 344.2 ms; git grep -P 2.7x;
C-locale git grep -E 8.2x; UTF-8 git grep -E 27.7x; grep -r 4.1x with the same
577 lines as rg. Same files only: rg -uuu -tc 192.8 ms, grep --include 5.7x.
ripgrep's default search was slower here than on the built tree (344 vs 288 ms);
I didn't investigate why.

### 23:25: ripgrep's file list against git's, on the kernel

```text
rg --files . | wc -l          95977
git ls-files | wc -l          96080
rg --files --hidden .         95977   (no change)
rg -L --files .              104257
```

Of the 103 tracked files ripgrep left out, 102 are symlinks (ripgrep doesn't
follow them without `-L`), and one is `Documentation/.renames.txt`, tracked but
matched by the kernel's `.gitignore` line 13, `.*`. The top-level dotfiles do
appear without `--hidden`: `.gitignore` re-includes them by name (`!.clang-format`
and so on, lines 113 onwards). `-L` follows symlinked directories and lists
files twice, hence the higher count.

## What broke

1. **`rg` waited on stdin.** Expected: `rg -l PATTERN` in a directory searches
   it. Actual: no output and no exit until killed. In this harness stdin is an
   open pipe, and with no path argument ripgrep searches stdin instead of the
   current directory. Reproduced with `sleep 10 | timeout 3 rg -l PATTERN`
   (exit 124) against the same with `.` (results, exit 0). Fix: always pass a
   path in scripts, or close stdin.
2. **hyperfine 2.0 refused shell syntax.** `Command ... contains unquoted shell
   syntax ('<')`. `-S default` was then misread as a command named `default`;
   `--shell=default` worked.
3. **No `/usr/bin/time`**, so the first build exited 127 after `make defconfig`.
   Timed with `date` instead.
4. **No `en_US.UTF-8` locale.** The README's Unicode `git grep` row used
   `en_US.UTF-8`; I used `C.UTF-8`, the only UTF-8 locale installed.

## Clean up

Nothing left running. The kernel trees, fixtures and binaries stay in the
session's scratch space and are not part of this repo.
