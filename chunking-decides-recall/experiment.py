#!/usr/bin/env python3
"""Does chunking or the vector database decide retrieval recall? Measure both on the same data.

Corpus: SQuAD v1.1 validation set (CC BY-SA 4.0): 48 Wikipedia articles, each rebuilt as one long
document by joining its paragraphs in order. Every question has a known answer span, so we know the
exact character range a retriever has to return.

A retrieved chunk is a HIT if it contains the whole answer span. recall@k = share of questions with a
hit among the top k chunks retrieved from the whole corpus (all 48 documents).

Two experiments, same embedding model throughout (all-MiniLM-L6-v2):
  1. chunking: many chunkers, one exact index (FAISS flat inner product)
  2. stores:   a few chunkers, four vector stores (FAISS exact, Chroma, Qdrant local, LanceDB)

Usage: python3 experiment.py [--questions 2000] [--seed 7] [--out results]
"""
import argparse
import json
import pathlib
import random
import re
import time

import numpy as np
import tiktoken
from datasets import load_dataset
from sentence_transformers import SentenceTransformer

MODEL = "sentence-transformers/all-MiniLM-L6-v2"
ENC = tiktoken.get_encoding("cl100k_base")


# ---------------------------------------------------------------- corpus

def build_corpus():
    ds = load_dataset("rajpurkar/squad", split="validation")
    docs, offsets, questions = {}, {}, []
    for row in ds:
        title, ctx = row["title"], row["context"]
        if title not in docs:
            docs[title], offsets[title] = "", {}
        if ctx not in offsets[title]:
            if docs[title]:
                docs[title] += "\n\n"
            offsets[title][ctx] = len(docs[title])
            docs[title] += ctx
        base = offsets[title][ctx]
        a_text, a_start = row["answers"]["text"][0], row["answers"]["answer_start"][0]
        questions.append({"id": row["id"], "title": title, "q": row["question"], "answer": a_text,
                          "start": base + a_start, "end": base + a_start + len(a_text)})
    return docs, questions


# ---------------------------------------------------------------- chunkers
# Each returns a list of (start_char, end_char) spans over the document text.

def token_chunks(text, size, overlap):
    toks = ENC.encode(text)
    # map token boundaries to character offsets through byte offsets
    spans, step = [], max(1, size - overlap)
    pieces = [ENC.decode_single_token_bytes(t) for t in toks]
    byte_pos = np.cumsum([0] + [len(p) for p in pieces])
    raw = text.encode("utf-8")

    def char_at(b):
        return len(raw[:b].decode("utf-8", errors="ignore"))

    for i in range(0, len(toks), step):
        j = min(len(toks), i + size)
        spans.append((char_at(byte_pos[i]), char_at(byte_pos[j])))
        if j == len(toks):
            break
    return spans


SENT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])")


def sentence_spans(text):
    spans, pos = [], 0
    for para in re.finditer(r"[^\n]+", text):
        p0 = para.start()
        last = 0
        for m in SENT.finditer(para.group()):
            spans.append((p0 + last, p0 + m.start()))
            last = m.end()
        spans.append((p0 + last, para.end()))
    return [s for s in spans if s[1] > s[0]]


def sentence_pack(text, max_tokens, overlap_sents=0):
    sents = sentence_spans(text)
    lens = [len(ENC.encode(text[a:b])) for a, b in sents]
    spans, i = [], 0
    while i < len(sents):
        j, n = i, 0
        while j < len(sents) and (n + lens[j] <= max_tokens or j == i):
            n += lens[j]
            j += 1
        spans.append((sents[i][0], sents[j - 1][1]))
        if j >= len(sents):
            break
        i = max(i + 1, j - overlap_sents)
    return spans


def paragraph_spans(text):
    return [(m.start(), m.end()) for m in re.finditer(r"[^\n]+", text)]


def whole_doc(text):
    return [(0, len(text))]


CHUNKERS = {
    "tokens-64": lambda t: token_chunks(t, 64, 0),
    "tokens-128": lambda t: token_chunks(t, 128, 0),
    "tokens-256": lambda t: token_chunks(t, 256, 0),
    "tokens-512": lambda t: token_chunks(t, 512, 0),
    "tokens-1024": lambda t: token_chunks(t, 1024, 0),
    "tokens-128-overlap-32": lambda t: token_chunks(t, 128, 32),
    "tokens-256-overlap-64": lambda t: token_chunks(t, 256, 64),
    "sentences": sentence_spans,
    "sentences-packed-128": lambda t: sentence_pack(t, 128),
    "sentences-packed-256": lambda t: sentence_pack(t, 256),
    "paragraphs": paragraph_spans,
    "whole-document": whole_doc,
}


# ---------------------------------------------------------------- stores

def search_faiss(emb, qemb, k):
    import faiss
    idx = faiss.IndexFlatIP(emb.shape[1])
    idx.add(emb)
    return idx.search(qemb, k)[1]


def search_chroma(emb, qemb, k):
    import chromadb
    client = chromadb.EphemeralClient()
    name = f"c{int(time.time()*1000)}"
    col = client.create_collection(name, metadata={"hnsw:space": "cosine"})
    ids = [str(i) for i in range(len(emb))]
    for s in range(0, len(emb), 5000):
        col.add(ids=ids[s:s + 5000], embeddings=emb[s:s + 5000].tolist())
    res = col.query(query_embeddings=qemb.tolist(), n_results=k)
    client.delete_collection(name)
    return np.array([[int(x) for x in row] for row in res["ids"]])


def search_qdrant(emb, qemb, k):
    from qdrant_client import QdrantClient, models
    c = QdrantClient(":memory:")
    c.create_collection("c", vectors_config=models.VectorParams(size=emb.shape[1], distance=models.Distance.COSINE))
    c.upload_points("c", [models.PointStruct(id=i, vector=v.tolist()) for i, v in enumerate(emb)])
    out = []
    for q in qemb:
        hits = c.query_points("c", query=q.tolist(), limit=k).points
        out.append([h.id for h in hits])
    return np.array(out)


def search_lancedb(emb, qemb, k, tmpdir):
    import lancedb
    db = lancedb.connect(str(tmpdir))
    name = f"t{int(time.time()*1000)}"
    tbl = db.create_table(name, data=[{"id": i, "vector": v.tolist()} for i, v in enumerate(emb)])
    out = []
    for q in qemb:
        rows = tbl.search(q.tolist()).metric("cosine").limit(k).to_list()
        out.append([r["id"] for r in rows])
    db.drop_table(name)
    return np.array(out)


# ---------------------------------------------------------------- run

def chunk_corpus(docs, chunker):
    chunks = []  # (title, start, end, text)
    for title, text in docs.items():
        for a, b in CHUNKERS[chunker](text):
            chunks.append((title, a, b, text[a:b]))
    return chunks


def recall(chunks, top, qs, ks=(1, 5, 10)):
    res = {}
    for k in ks:
        hit = 0
        for qi, q in enumerate(qs):
            for ci in top[qi][:k]:
                t, a, b, _ = chunks[ci]
                if t == q["title"] and a <= q["start"] and q["end"] <= b:
                    hit += 1
                    break
        res[f"recall@{k}"] = round(hit / len(qs), 4)
    return res


def recall_at_budget(chunks, top, qs, budgets=(256, 512, 1024, 2048)):
    """Hit if the answer lies inside the first B tokens of context built from the ranked chunks.

    Plain recall@k rewards big chunks: one 6,600-token chunk 'contains' far more answers than one
    sentence. A fixed context budget is what an LLM actually gets, so this is the fair comparison.
    """
    res = {}
    tok_cache = {}
    for B in budgets:
        hit = 0
        for qi, q in enumerate(qs):
            left = B
            for ci in top[qi]:
                if left <= 0:
                    break
                t, a, b, text = chunks[ci]
                if ci not in tok_cache:
                    tok_cache[ci] = ENC.encode(text)
                toks = tok_cache[ci]
                if len(toks) <= left:
                    vis_end, left = b, left - len(toks)
                else:
                    vis_end, left = a + len(ENC.decode(toks[:left])), 0
                if t == q["title"] and a <= q["start"] and q["end"] <= vis_end:
                    hit += 1
                    break
        res[f"recall@{B}tok"] = round(hit / len(qs), 4)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", default="results")
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    out.mkdir(exist_ok=True)

    docs, questions = build_corpus()
    random.Random(a.seed).shuffle(questions)
    qs = questions[: a.questions]
    model = SentenceTransformer(MODEL)
    print(f"{len(docs)} documents, {sum(len(t) for t in docs.values()):,} characters; "
          f"{len(questions)} questions, using {len(qs)} (seed {a.seed}); model max_seq_length={model.max_seq_length}")
    qemb = model.encode([q["q"] for q in qs], batch_size=64, normalize_embeddings=True, convert_to_numpy=True)

    rows = []
    cache = {}
    for name in CHUNKERS:
        t0 = time.time()
        chunks = chunk_corpus(docs, name)
        texts = [c[3] for c in chunks]
        ntok = [len(ENC.encode(t)) for t in texts]
        # how much of each chunk the embedder can actually see (WordPiece tokens, truncated at max_seq_length)
        wp = [len(model.tokenizer(t, add_special_tokens=True)["input_ids"]) for t in texts]
        truncated = sum(1 for n in wp if n > model.max_seq_length)
        emb = model.encode(texts, batch_size=64, normalize_embeddings=True, convert_to_numpy=True)
        top = search_faiss(emb, qemb, 50)
        r = {"experiment": "chunking", "chunker": name, "store": "faiss-flat (exact)", "chunks": len(chunks),
             "median_tokens": int(np.median(ntok)), "truncated_chunks": truncated,
             "seconds": round(time.time() - t0, 1), **recall(chunks, top, qs),
             **recall_at_budget(chunks, top, qs)}
        rows.append(r)
        cache[name] = (chunks, emb)
        print(json.dumps(r))

    tmp = out / "lancedb-tmp"
    for name in ("tokens-128", "paragraphs", "tokens-1024"):
        chunks, emb = cache[name]
        for store, fn in (("faiss-flat (exact)", search_faiss), ("chroma (HNSW)", search_chroma),
                          ("qdrant-local", search_qdrant), ("lancedb", lambda e, q, k: search_lancedb(e, q, k, tmp))):
            t0 = time.time()
            top = fn(emb, qemb, 10)
            r = {"experiment": "stores", "chunker": name, "store": store, "chunks": len(chunks),
                 "seconds": round(time.time() - t0, 1), **recall(chunks, top, qs),
                 **recall_at_budget(chunks, top, qs, budgets=(512, 1024))}
            rows.append(r)
            print(json.dumps(r))

    (out / "results.json").write_text(json.dumps({"model": MODEL, "questions": len(qs), "seed": a.seed,
                                                  "rows": rows}, indent=1))


if __name__ == "__main__":
    main()
