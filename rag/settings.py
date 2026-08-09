"""Shared settings for knowledge-base ingestion and retrieval."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

CHROMA_PATH = PROJECT_ROOT / "chroma-data"
COLLECTION_NAME = "fact_check_knowledge_base"
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

PROCESSED_DATA_PATH = PROJECT_ROOT / "ml" / "data" / "knowledge_base" / "processed"

# Includes special tokens; the chunker will reserve space for them.
MAX_EMBEDDING_TOKENS = 256
CHUNK_OVERLAP_TOKENS = 50
EMBEDDING_BATCH_SIZE = 32
