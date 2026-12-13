"""pgvector benchmark: load N synthetic embeddings, then measure exact search,
HNSW build, HNSW search (recall and latency) and filtered search.

Usage: python3 bench.py <rows> <socket-dir> <output-dir> [maintenance_work_mem]

The data is synthetic: 384-dimension unit vectors drawn around 2,000 random
cluster centres, so that nearest neighbours mean something. It is not real
text embeddings. Each row also gets a "tenant" (0-99, uniform), used for the
filtered queries. Queries are fresh points from the same distribution.
"""
import json, sys, time, statistics
import numpy as np
import psycopg
from pgvector.psycopg import register_vector

ROWS = int(sys.argv[1])
SOCK = sys.argv[2]
OUT = sys.argv[3]
MWM = sys.argv[4] if len(sys.argv) > 4 else None  # optional maintenance_work_mem for the index build, e.g. 4GB
TAG = f"{ROWS}" + (f"-mwm{MWM}" if MWM else "")
DIM, CENTRES, NOISE = 384, 2000, 0.35
N_QUERIES, K, TENANT = 100, 10, 7
rng = np.random.default_rng(42)
log = []


def say(msg):
    line = f"{time.strftime('%H:%M:%S')} {msg}"
    print(line, flush=True)
    log.append(line)


def unit(a):
    return (a / np.linalg.norm(a, axis=1, keepdims=True)).astype(np.float32)


centres = rng.standard_normal((CENTRES, DIM))


def sample(n):
    c = centres[rng.integers(0, CENTRES, n)]
    return unit(c + NOISE * rng.standard_normal((n, DIM)))


def pct(xs, p):
    return float(np.percentile(xs, p))


conn = psycopg.connect(host=SOCK, dbname="postgres", user="postgres", autocommit=True,
                       options="-c client_encoding=UTF8")
notices = []
conn.add_notice_handler(lambda d: notices.append(d.message_primary))
register_vector(conn)
cur = conn.cursor()
ver = cur.execute("select extversion from pg_extension where extname='vector'").fetchone()[0]
say(f"pgvector {ver}, rows={ROWS}, dim={DIM}")

cur.execute("drop table if exists items")
cur.execute(f"create table items (id bigint primary key, tenant int not null, embedding vector({DIM}) not null)")
t0 = time.perf_counter()
with cur.copy("copy items (id, tenant, embedding) from stdin with (format binary)") as cp:
    cp.set_types(["int8", "int4", "vector"])
    done = 0
    while done < ROWS:
        n = min(50_000, ROWS - done)
        vecs = sample(n)
        tenants = rng.integers(0, 100, n)
        for i in range(n):
            cp.write_row((done + i, int(tenants[i]), vecs[i]))
        done += n
load_s = time.perf_counter() - t0
cur.execute("analyze items")
table_mb = cur.execute("select pg_total_relation_size('items') / 1048576.0").fetchone()[0]
say(f"loaded in {load_s:.1f}s, table+pkey {table_mb:.0f} MB")

queries = sample(N_QUERIES)
SQL = "select id from items order by embedding <=> %s limit %s"
SQL_F = "select id from items where tenant = %s order by embedding <=> %s limit %s"


def run(sql, args_for, n=N_QUERIES):
    lat, res = [], []
    for q in queries[:n]:
        t = time.perf_counter()
        rows = cur.execute(sql, args_for(q)).fetchall()
        lat.append((time.perf_counter() - t) * 1000)
        res.append([r[0] for r in rows])
    return lat, res


def recall(res, truth):
    return statistics.mean(len(set(r) & set(t)) / len(t) for r, t in zip(res, truth) if t)


# Exact search, no index (parallel sequential scan)
lat_exact, truth = run(SQL, lambda q: (q, K))
_, truth_f = run(SQL_F, lambda q: (TENANT, q, K))
say(f"exact: p50 {pct(lat_exact,50):.1f} ms, p95 {pct(lat_exact,95):.1f} ms")

# HNSW build, pgvector defaults (m=16, ef_construction=64)
notices.clear()
if MWM:
    cur.execute(f"set maintenance_work_mem = '{MWM}'")
t0 = time.perf_counter()
cur.execute("create index items_hnsw on items using hnsw (embedding vector_cosine_ops)")
build_s = time.perf_counter() - t0
index_mb = cur.execute("select pg_relation_size('items_hnsw') / 1048576.0").fetchone()[0]
build_notices = [n.decode() if isinstance(n, bytes) else str(n) for n in notices]
say(f"hnsw built in {build_s:.1f}s, index {index_mb:.0f} MB, notices: {build_notices}")

results = {"rows": ROWS, "maintenance_work_mem": MWM or "2GB (server setting)", "dim": DIM, "pgvector": ver, "load_s": round(load_s, 1),
           "table_mb": round(float(table_mb)), "index_mb": round(float(index_mb)),
           "build_s": round(build_s, 1), "build_notices": build_notices,
           "exact": {"p50_ms": round(pct(lat_exact, 50), 1), "p95_ms": round(pct(lat_exact, 95), 1)},
           "hnsw": {}, "filtered": {}}

for ef in (40, 200, 400):
    cur.execute(f"set hnsw.ef_search = {ef}")
    run(SQL, lambda q: (q, K), n=10)  # warm up
    lat, res = run(SQL, lambda q: (q, K))
    r = {"p50_ms": round(pct(lat, 50), 2), "p95_ms": round(pct(lat, 95), 2), "recall_at_10": round(recall(res, truth), 3)}
    results["hnsw"][f"ef_search={ef}"] = r
    say(f"hnsw ef_search={ef}: {r}")
cur.execute("reset hnsw.ef_search")

# Filtered search: 1% of rows match. Iterative scans are on by default in 1.0.
for mode in ("default", "relaxed_order", "off"):
    if mode != "default":
        cur.execute(f"set hnsw.iterative_scan = {mode}")
    lat, res = run(SQL_F, lambda q: (TENANT, q, K))
    full = sum(len(x) == K for x in res) / len(res)
    r = {"p50_ms": round(pct(lat, 50), 2), "p95_ms": round(pct(lat, 95), 2),
         "recall_at_10": round(recall(res, truth_f), 3), "queries_with_10_rows": round(full, 2),
         "mean_rows_returned": round(statistics.mean(len(x) for x in res), 1)}
    results["filtered"][f"iterative_scan={mode}"] = r
    say(f"filtered (tenant={TENANT}, 1% of rows), iterative_scan={mode}: {r}")
cur.execute("reset hnsw.iterative_scan")
cur.execute("show hnsw.iterative_scan")
results["iterative_scan_default"] = str(cur.fetchone()[0])

plan = cur.execute("explain (analyze, buffers, costs off) " + SQL.replace("%s", "(select embedding from items where id = 1)", 1).replace("%s", "10")).fetchall()
results["explain"] = [p[0].decode() if isinstance(p[0], bytes) else str(p[0]) for p in plan]

with open(f"{OUT}/bench-{TAG}.json", "w") as f:
    json.dump(results, f, indent=2)
with open(f"{OUT}/bench-{TAG}.log", "w") as f:
    f.write("\n".join(log) + "\n")
say("done")
