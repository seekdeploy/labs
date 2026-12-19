# Run log: chunking-decides-recall

- **Writer:** Idris Okonjo
- **Started:** 2026-12-10
- **Environment:** Linux container, 4 vCPU, 16 GB RAM, no GPU
- **Versions:** Python 3.12 venv; torch 2.5.1+cpu, sentence-transformers 3.3.1 (all-MiniLM-L6-v2), transformers 4.57.6, faiss-cpu 1.9.0.post1, chromadb 0.6.3, qdrant-client 1.12.1 (local in-memory mode), lancedb 0.17.0, datasets 3.2.0, tiktoken 0.8.0 (cl100k_base, for chunk sizes)

Times are UTC.

## Log

### 2026-12-10, before 19:22: setup and design

The corpus is the SQuAD v1.1 validation set (CC BY-SA 4.0), downloaded from Hugging Face (`rajpurkar/squad`). It has 48 Wikipedia articles. I rebuilt each article as one long document by joining its paragraphs in order, 1,604,569 characters in total. Each of the 10,570 questions has a known answer span, so I know exactly which characters a retriever has to return. A chunk counts as a hit only if it contains the whole answer span.

Twelve chunkers ran against one exact index (FAISS flat inner product): fixed token windows from 64 to 1,024 tokens, two of them with overlap, sentence chunks, sentences packed to 128 and 256 tokens, paragraphs, and one chunk per document. Then three of the chunkers ran through four vector stores with the same embeddings. All four are open source and run locally: FAISS exact, Chroma (HNSW, cosine), Qdrant in local in-memory mode, and LanceDB.

### 2026-12-10 19:22 to about 19:30: trial run, 200 questions

```text
tokens-1024     350 chunks   recall@1 0.31   recall@5 0.705   recall@10 0.83
paragraphs     2137 chunks   recall@1 0.59   recall@5 0.85    recall@10 0.895
whole-document   48 chunks   recall@1 0.74   recall@5 0.89    recall@10 0.935
```

The trial run exposed a problem with the metric. One chunk per document scored the **best** recall at every k. Of course it did: with 48 documents, retrieving the right Wikipedia article is easy, and the article "contains" every answer. That's useless to a language model that gets a few hundred or a thousand tokens of context. Plain recall@k rewards big chunks.

I added `recall_at_budget`. It fills a fixed context budget (256, 512, 1,024 and 2,048 tokens) with the ranked chunks in order, cutting the last one off where the budget runs out, and counts a hit only if the answer falls inside that visible text. That's the comparison that matches what an LLM actually receives. The chunking runs retrieve the top 50 chunks so the budget can be filled. The store runs retrieve the top 10, which fills 1,024 tokens for these chunkers.

### 2026-12-10 19:30 to 19:38: full run, 2,000 questions (seed 7)

```text
48 documents, 1,604,569 characters; 10570 questions, using 2000 (seed 7); model max_seq_length=256
```

Results are in `results/results.json`, and `summarize.py` writes `summary.md`. Headline numbers, recall within a 1,024-token budget:

| Chunker | Recall in 1,024 tokens |
|---|---:|
| sentences | 0.898 |
| paragraphs | 0.884 |
| 128-token windows, 32 overlap | 0.863 |
| 128-token windows | 0.820 |
| 256-token windows | 0.740 |
| 512-token windows | 0.516 |
| 1,024-token windows | 0.330 |
| one chunk per document | 0.157 |

Changing the store changed almost nothing. On the same chunks and embeddings, the four stores agreed to within 0.001 on every metric: Chroma's approximate HNSW index returned a slightly different top 10 for a handful of the 2,000 questions.

### The embedder doesn't see long chunks

all-MiniLM-L6-v2 truncates input at 256 word-piece tokens. I counted how many chunks exceed that limit: 537 of 1,330 for 256-token windows (sizes are cl100k tokens, and word pieces run a little longer), 652 of 676 for 512-token windows, and 338 of 350 for 1,024-token windows (the rest are short end-of-document windows). For those chunks, the text past the cut-off is in your database and in your prompt, but it never influenced retrieval. That's a big part of why large windows do so badly here.

## What broke

1. **The first metric rewarded giant chunks.** Plain recall@k made "one chunk per document" the winner. I replaced it with recall within a fixed token budget. Both metrics are kept in the results so the effect is visible.
2. **No progress output in the trial run.** Python buffered stdout when piped, so the 200-question run showed nothing until it finished. The full run used `python -u`.
3. **Store rows differ slightly from chunking rows in one cell.** The paragraphs row reads 0.815 at 512 tokens in the chunking table and 0.8145 in the store table, because the store runs retrieve 10 chunks instead of 50. It's not a store difference.
