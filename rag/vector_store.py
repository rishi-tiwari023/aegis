"""Persistent ChromaDB storage for fact-check evidence."""

import chromadb

from rag.settings import CHROMA_PATH, COLLECTION_NAME


def get_collection():
    """Open the knowledge-base collection; embeddings are supplied explicitly."""
    client = chromadb.PersistentClient(path=str(CHROMA_PATH))

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=None,
        configuration={"hnsw": {"space": "cosine"}},
    )

    if collection.configuration["hnsw"]["space"] != "cosine":
        raise ValueError("Existing collection must use cosine distance.")

    return collection


if __name__ == "__main__":
    collection = get_collection()
    print("Collection:", collection.name)
    print("Records:", collection.count())
    print("Storage:", CHROMA_PATH)
