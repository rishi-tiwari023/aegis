"""Shared embedding generation for ingestion and retrieval."""

import numpy as np
from sentence_transformers import SentenceTransformer

from rag.settings import (
    EMBEDDING_BATCH_SIZE,
    EMBEDDING_MODEL,
    MAX_EMBEDDING_TOKENS,
)


class Embedder:
    def __init__(self):
        self.model = SentenceTransformer(
            EMBEDDING_MODEL,
            local_files_only=True,
        )
        self.tokenizer = self.model.tokenizer
        self.max_tokens = min(
            MAX_EMBEDDING_TOKENS,
            self.model.max_seq_length,
        )

    def encode(self, texts: list[str]) -> list[list[float]]:
        if not isinstance(texts, list):
            raise TypeError("texts must be a list of strings.")

        if not texts:
            return []

        for index, text in enumerate(texts):
            if not isinstance(text, str) or not text.strip():
                raise ValueError(f"Text {index} is empty or invalid.")

            tokens = self.tokenizer(
                text,
                add_special_tokens=True,
                truncation=False,
                verbose=False,
            )["input_ids"]

            if len(tokens) > self.max_tokens:
                raise ValueError(
                    f"Text {index} has {len(tokens)} tokens; "
                    f"limit is {self.max_tokens}. Chunk it first."
                )

        vectors = self.model.encode(
            texts,
            batch_size=EMBEDDING_BATCH_SIZE,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )

        if vectors.shape != (len(texts), 384):
            raise ValueError(f"Unexpected embedding shape: {vectors.shape}")

        if not np.isfinite(vectors).all():
            raise ValueError("Embeddings contain non-finite values.")

        return vectors.tolist()
