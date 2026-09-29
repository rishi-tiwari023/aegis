# Knowledge-base ingestion

## Setup

Requires Python, chromadb, sentence-transformers, and numpy.
Locally tested with ChromaDB 1.5.9 and Sentence Transformers 6.1.0.

Download the embedding model once:

```powershell
.\.venv\Scripts\python.exe -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')"
```

The ingestion code subsequently loads the model from the local cache.

## Storage

- Local persistent directory: `chroma-data/`
- Collection: `fact_check_knowledge_base`
- Distance metric: cosine
- Embedding model: `sentence-transformers/all-MiniLM-L6-v2`
- Dimensions: 384
- Embeddings are normalized.
- Database files are excluded from Git.

This implementation uses local persistent storage. The existing backend
uses an HTTP ChromaDB server and defaults to collection `fact_checking`.
These settings and embedding generation must be aligned during integration.

## Input

Accepts one processed JSONL file or a directory containing JSONL files.

Each record requires non-empty string fields:

- claim
- evidence
- source_url
- source_name
- date
- topic
- verdict

Duplicate source URLs within an input run are rejected.
Required-field validation does not establish factual accuracy.

WHO articles are reference documents. Their UNVERIFIED value is a
schema placeholder, not a judgment that WHO information is unreliable.

## Run

From the repository root:

```powershell
.\.venv\Scripts\python.exe -m rag.ingest --input "PATH_TO_PROCESSED_FILE.jsonl"
```

Without `--input`, the default is
`ml/data/knowledge_base/processed/`.

Provide only reviewed input files. Avoid combining old summaries and
corrected full-text records for the same URLs.

## Chunking adjustment

The task allocation proposes 512-token chunks with 50-token overlap.

The selected model's observed default limit is 256 tokens.
This implementation therefore limits chunks to 256 tokens including
special tokens, preserving whole whitespace-separated words.

Overlap is approximately 50 tokens and may be smaller to preserve words.
Every chunk is tokenized again to verify its actual length.
The embedder rejects oversized input rather than silently truncating it.

This departure from the proposed chunk size needs review.

## Re-ingestion

Document IDs are SHA-256 hashes of source URLs.
Chunk IDs combine the document ID and chunk index.

Re-running ingestion updates existing chunks without adding duplicates.
Obsolete chunks for an updated document are deleted after its replacement
batches succeed.

Documents absent from the input are retained.
Changing a source URL creates a different document identity.
Updates are not transactional across batches; rerun after a partial failure.

## Local verification

Pilot corpus: five WHO articles.

Observed results:

- 54 stored chunks
- 384 dimensions per vector
- All stored vectors finite and normalized
- Cosine distance configured
- Repeat ingestion retained 54 records
- Twenty random chunk previews and their metadata inspected
- An obesity query returned the obesity article in all three top results
- Ingestion took approximately nine seconds locally

These checks demonstrate basic ingestion and search, not general
retrieval accuracy or production readiness.

## Data preparation and remaining work

The pilot used corrected WHO article-body extraction and a processor
with its 12,000-character truncation removed.

Those corrections currently exist in the separate local Phase 0 tools
folder and are not included in this branch. They need a separate tracked
fix for reproducible data preparation.

Some source spacing artifacts remain. Other collected sources still
need extraction review before ingestion.

Pending work includes automated regression tests, broader corpus
coverage, retrieval and reranking, 50+ labeled evaluation queries,
and integration with the backend and Fact-Shield.
