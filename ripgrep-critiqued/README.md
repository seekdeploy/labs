# ripgrep, critiqued

Build for [ripgrep, critiqued: where the fastest grep is the wrong tool](https://seekanddeploy.io/news/ripgrep-critiqued) by Wren Halloran.

## What this is

Re-runs the Linux-kernel comparisons from ripgrep's own README against
`git grep` and GNU grep, checks how much of ripgrep's lead is parallelism, and
tests the defaults that make it the wrong tool in some jobs: ignore rules,
hidden files, binary detection, encodings, multiline patterns and reading stdin.

## Requirements

- Ubuntu 24.04.5 x86_64, 4 vCPU, 15 GB RAM
- ripgrep 16.0.0 (official musl release binary, checksum verified)
- hyperfine 2.0.0 (official release binary)
- GNU grep 3.11 and git 2.43.0 from Ubuntu
- Linux v7.3 (`git clone --depth 1 --branch v7.3`), plus a copy built with
  `make defconfig && make -j4` (needs gcc, flex, bison, bc, libelf-dev, libssl-dev)

## Run it

```bash
git clone --depth 1 --branch v7.3 https://github.com/torvalds/linux linux
cp -a linux linux-built && (cd linux-built && make defconfig && make -j4)

./bench.sh linux-built built < /dev/null           # README benchmarks, built tree
./bench.sh linux clean < /dev/null                 # same, clean tree
./bench-threads.sh linux-built built < /dev/null   # rg with -j1 and --sort path

./make-fixtures.sh fx                              # synthetic edge-case fixtures
./edge-ignore.sh fx < /dev/null                    # ignore rules, hidden files, no .git
./edge-content.sh fx < /dev/null                   # binary, encodings, multiline
```

Set `RG=/path/to/rg` and `HYPERFINE=/path/to/hyperfine` to use specific binaries.
Run everything with stdin closed (`< /dev/null`): see What broke.

## What broke

- **ripgrep hung in my harness.** With no path argument and stdin an open pipe,
  `rg PATTERN` searches stdin and waits forever. Passing `.` fixes it.
- **hyperfine 2.0 refused my commands** until I chose a shell explicitly
  (`--shell=default`), because they contain `<`.
- **The first kernel build never started**: `/usr/bin/time` isn't installed.
- **`en_US.UTF-8` isn't installed here**, so the README's "git grep (Unicode)"
  row was run with `C.UTF-8`.

Full detail in [RUN-LOG.md](RUN-LOG.md).
