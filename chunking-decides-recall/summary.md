Model: sentence-transformers/all-MiniLM-L6-v2 · questions: 2000 (seed 7)

## Chunking (one exact index)

| Chunker | Chunks | Median tokens | Truncated by embedder | recall@5 | recall@10 | recall in 512 tokens | recall in 1,024 tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| tokens-64 | 5237 | 64 | 0 | 0.720 | 0.780 | 0.763 | 0.818 |
| tokens-128 | 2631 | 128 | 0 | 0.767 | 0.838 | 0.734 | 0.820 |
| tokens-256 | 1330 | 256 | 537 | 0.769 | 0.851 | 0.631 | 0.740 |
| tokens-512 | 676 | 512 | 652 | 0.665 | 0.785 | 0.391 | 0.516 |
| tokens-1024 | 350 | 1024 | 338 | 0.660 | 0.796 | 0.253 | 0.330 |
| tokens-128-overlap-32 | 3483 | 128 | 0 | 0.809 | 0.882 | 0.785 | 0.863 |
| tokens-256-overlap-64 | 1745 | 256 | 713 | 0.816 | 0.886 | 0.665 | 0.783 |
| sentences | 10487 | 28 | 1 | 0.783 | 0.843 | 0.865 | 0.898 |
| sentences-packed-128 | 3097 | 112 | 1 | 0.811 | 0.879 | 0.805 | 0.875 |
| sentences-packed-256 | 1439 | 239 | 142 | 0.800 | 0.869 | 0.650 | 0.779 |
| paragraphs | 2137 | 144 | 167 | 0.861 | 0.913 | 0.815 | 0.884 |
| whole-document | 48 | 6600 | 48 | 0.882 | 0.929 | 0.084 | 0.157 |

## Vector stores (same embeddings, same chunks)

| Chunker | Store | recall@1 | recall@5 | recall@10 | recall in 1,024 tokens |
|---|---|---:|---:|---:|---:|
| tokens-128 | faiss-flat (exact) | 0.5105 | 0.7670 | 0.8380 | 0.8200 |
| tokens-128 | chroma (HNSW) | 0.5105 | 0.7670 | 0.8380 | 0.8205 |
| tokens-128 | qdrant-local | 0.5105 | 0.7670 | 0.8380 | 0.8200 |
| tokens-128 | lancedb | 0.5105 | 0.7670 | 0.8380 | 0.8200 |
| paragraphs | faiss-flat (exact) | 0.6260 | 0.8610 | 0.9135 | 0.8825 |
| paragraphs | chroma (HNSW) | 0.6260 | 0.8605 | 0.9125 | 0.8815 |
| paragraphs | qdrant-local | 0.6260 | 0.8610 | 0.9135 | 0.8825 |
| paragraphs | lancedb | 0.6260 | 0.8610 | 0.9135 | 0.8825 |
| tokens-1024 | faiss-flat (exact) | 0.3230 | 0.6600 | 0.7965 | 0.3300 |
| tokens-1024 | chroma (HNSW) | 0.3230 | 0.6600 | 0.7965 | 0.3300 |
| tokens-1024 | qdrant-local | 0.3230 | 0.6600 | 0.7965 | 0.3300 |
| tokens-1024 | lancedb | 0.3230 | 0.6600 | 0.7965 | 0.3300 |
