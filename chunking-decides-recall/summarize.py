#!/usr/bin/env python3
"""Turn results/results.json into summary.md (two tables: chunkers, and stores)."""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
d = json.loads((HERE / "results" / "results.json").read_text())
L = [f"Model: {d['model']} · questions: {d['questions']} (seed {d['seed']})", "",
     "## Chunking (one exact index)", "",
     "| Chunker | Chunks | Median tokens | Truncated by embedder | recall@5 | recall@10 | recall in 512 tokens | recall in 1,024 tokens |",
     "|---|---:|---:|---:|---:|---:|---:|---:|"]
for r in d["rows"]:
    if r["experiment"] == "chunking":
        L.append(f"| {r['chunker']} | {r['chunks']} | {r['median_tokens']} | {r['truncated_chunks']} | "
                 f"{r['recall@5']:.3f} | {r['recall@10']:.3f} | {r['recall@512tok']:.3f} | {r['recall@1024tok']:.3f} |")
L += ["", "## Vector stores (same embeddings, same chunks)", "",
      "| Chunker | Store | recall@1 | recall@5 | recall@10 | recall in 1,024 tokens |", "|---|---|---:|---:|---:|---:|"]
for r in d["rows"]:
    if r["experiment"] == "stores":
        L.append(f"| {r['chunker']} | {r['store']} | {r['recall@1']:.4f} | {r['recall@5']:.4f} | {r['recall@10']:.4f} | {r['recall@1024tok']:.4f} |")
(HERE / "summary.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
