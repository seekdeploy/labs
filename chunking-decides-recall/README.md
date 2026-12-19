# Chunking decides your recall more than your database does

The build behind the article [Chunking decides your recall more than your database does](https://seekanddeploy.io/news/chunking-decides-recall), by Idris Okonjo.

## What this is

It measures retrieval recall on 2,000 SQuAD questions over 48 long Wikipedia documents. First it varies the chunker (12 strategies, one exact index), then the vector store (FAISS, Chroma, Qdrant local, LanceDB, all with the same embeddings). The headline metric is recall within a fixed context budget, because plain recall@k rewards bigger chunks.

## Requirements

- Python 3.10+, CPU only. The full run took about 8 minutes on 4 vCPU.
- `pip install --index-url https://download.pytorch.org/whl/cpu torch==2.5.1`
- `pip install sentence-transformers==3.3.1 chromadb==0.6.3 qdrant-client==1.12.1 lancedb==0.17.0 faiss-cpu==1.9.0.post1 datasets==3.2.0 tiktoken==0.8.0`

## Run it

```bash
python -u experiment.py --questions 2000 --seed 7 --out results
python summarize.py
```

## Data and licence

The data is the SQuAD v1.1 validation set (Rajpurkar et al.), CC BY-SA 4.0, downloaded at run time from Hugging Face (`rajpurkar/squad`). It isn't redistributed here.

## What broke

- Plain recall@k made "one chunk per document" the winner, so I added recall within a fixed token budget.
- The embedder truncates at 256 word pieces, so long chunks are partly invisible to retrieval.

The full detail is in [RUN-LOG.md](RUN-LOG.md).
