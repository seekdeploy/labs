# pgvector first

The build behind ["pgvector first: when you don't need a vector database
yet"](https://seekanddeploy.io/news/pgvector-first).

It loads synthetic embeddings into PostgreSQL 16 with pgvector 1.0.0 at three
sizes (100,000, 300,000 and 1,000,000 rows), then measures:

- exact nearest-neighbour search with no index (a parallel sequential scan);
- building an HNSW index with pgvector's defaults (`m = 16`,
  `ef_construction = 64`), and its size;
- HNSW search latency and recall@10 against the exact answer, at
  `hnsw.ef_search` 40 (the default), 200 and, in one run, 400;
- a filtered query (`WHERE tenant = 7`, which matches 1% of rows) with
  pgvector's iterative index scans at their default (`strict_order`),
  `relaxed_order`, and `off`.

**The data is synthetic.** Each row is a 384-dimension unit vector drawn
around one of 2,000 random cluster centres, plus a random "tenant" from 0 to
99. That's enough to make nearest neighbours meaningful, but it isn't real
text embeddings. Recall on real embeddings may be better or worse. Treat the
recall figures as a demonstration of how to measure it, not a prediction for
your data.

## Run it

Needs PostgreSQL 16 with pgvector 1.0.0 (built from the `v1.0.0` tag, see
RUN-LOG.md), Python 3 with `numpy`, `psycopg[binary]` 3.2 and `pgvector`
0.4. Run as root, because the script starts Postgres as the `postgres` user.

```bash
scripts/start-postgres.sh /srv/pgvector-bench          # throwaway cluster, Unix socket only
python3 scripts/bench.py 100000  /srv/pgvector-bench/sock output
python3 scripts/bench.py 300000  /srv/pgvector-bench/sock output
python3 scripts/bench.py 1000000 /srv/pgvector-bench/sock output
python3 scripts/bench.py 1000000 /srv/pgvector-bench/sock output 4GB   # build with more memory
```

Each run drops and recreates the `items` table, so the runs are independent.
The random seed is fixed, so the data is the same every time. The HNSW build
uses parallel workers and random levels, so recall varies a little between
builds.

## Files

- `scripts/start-postgres.sh`: initdb and start a throwaway cluster with the
  settings used (shared_buffers 4GB, maintenance_work_mem 2GB, 3 parallel
  maintenance workers).
- `scripts/bench.py`: load, measure, write `output/bench-<rows>.json` and a
  `.log`.
- `output/`: the results quoted in the article.
- `RUN-LOG.md`: what was run, on what, and what broke.
