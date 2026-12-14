# Run log: pgvector-first

- **Writer:** Petra Lindqvist
- **Measured:** 2026-12-12 (100k trial) and 2026-12-13 (all runs quoted)
- **Machine:** cloud container (SeekDeploy writer session), 4 vCPU Intel Xeon
  @ 2.30GHz, 15 GiB RAM, no GPU. Everything ran locally; no hosted service and
  no paid API was used.
- **Database:** PostgreSQL 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1).
- **pgvector:** 1.0.0, built from the `v1.0.0` tag of
  `github.com/pgvector/pgvector` (commit 5ffa949, "Version bump to 1.0.0",
  8 Dec 2026). Ubuntu's own package was 0.6.0, so I removed it and built the
  release with `make && make install`.
- **Client:** Python 3.13, psycopg 3.2.13, pgvector-python 0.4.2, numpy 2.5.3.

## Settings

`shared_buffers = 4GB`, `maintenance_work_mem = 2GB`,
`max_parallel_maintenance_workers = 3`, `max_parallel_workers_per_gather = 3`,
`work_mem = 64MB`, `jit = off`. Unix socket only. HNSW with pgvector defaults
(`m = 16`, `ef_construction = 64`), cosine distance. 100 queries per
measurement, top 10.

## Results, 13 December

| Rows | Table (MB) | HNSW index (MB) | Build (s) | Exact p50 (ms) | HNSW p50, ef 40 (ms) | Recall@10, ef 40 | Recall@10, ef 200 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 100,000 | 159 | 195 | 9.4 | 21.8 | 0.43 | 0.969 | 0.999 |
| 300,000 | 476 | 586 | 25.4 | 58.8 | 0.54 | 0.854 | 0.978 |
| 1,000,000 | 1,584 | 1,953 | 110.0 | 181.6 | 1.16 | 0.809 | 0.846 |
| 1,000,000, built with 4GB | 1,584 | 1,953 | 104.7 | 153.2 | 1.18 | 0.840 | 0.894 |

The 4GB run also measured ef_search 400: p50 2.12 ms, p95 4.50 ms, recall@10
0.947.

Filtered queries (`WHERE tenant = 7`, 1% of rows), p50 / p95 latency and
recall@10:

| Rows | Iterative scan default (strict_order) | relaxed_order | off |
|---:|---|---|---|
| 100,000 | 9.2 / 14.7 ms, 0.729 | 7.3 / 10.8 ms, 0.874 | 0.41 / 0.68 ms, 0.051, avg 0.5 rows |
| 300,000 | 9.3 / 29.8 ms, 0.670 | 7.9 / 12.4 ms, 0.855 | 0.59 / 0.91 ms, 0.031, avg 0.3 rows |
| 1,000,000 | 13.6 / 55.9 ms, 0.657 | 8.4 / 17.9 ms, 0.819 | 1.08 / 1.73 ms, 0.041, avg 0.5 rows |

With iterative scans off, the index returns the 40 nearest candidates and
Postgres filters them afterwards, so about 1% survive: on average fewer than
one row instead of ten. With them on, every query returned 10 rows.

Raw numbers: `output/bench-*.json` and `output/bench-*.log`.

## What broke

### 1. Ubuntu's pgvector was an old release

`apt-cache policy postgresql-16-pgvector` offered 0.6.0 (released January 2024). pgvector 1.0.0 had
shipped four days earlier and changes defaults this piece measures (iterative
scans on by default). I removed the package and built the tag from source.

### 2. Postgres crashed mid-load (12 December)

The first 300k run died with `PANIC: could not open file ".../global/pg_control":
Permission denied`. The data directory was inside my session's scratch area,
whose folder permissions were reset to owner-only while the server (running as
`postgres`) was up. Moving the data directory to `/srv/pgvector-bench` fixed
it. Nothing to do with pgvector.

### 3. The HNSW graph outgrew maintenance_work_mem at 1M rows

The first 1M build printed `hnsw graph no longer fits into
maintenance_work_mem after 966186 tuples`, and its recall was lower than at
300k even at ef_search 200 (0.846). I rebuilt with 4GB: the notice went away
and recall at ef 200 rose to 0.894. Recall still falls with size on this data,
so memory isn't the whole explanation. I used one build per setting, and HNSW
builds aren't deterministic, so small differences between runs aren't
meaningful.

### 4. Strict ordering gave lower filtered recall than relaxed

I expected the default `strict_order` to be at least as accurate as
`relaxed_order`. On this data it was lower at every size (0.66–0.73 against
0.82–0.87). I haven't traced why. pgvector stops an iterative scan after
`hnsw.max_scan_tuples` (20,000 by default), which may cut strict scans short;
I didn't test that, so the article reports the numbers, not a cause.

### 5. A client bug cost one run

psycopg returned text as bytes because the throwaway cluster was initialised
with the C locale (SQL_ASCII). I set `client_encoding=UTF8` on the connection.
