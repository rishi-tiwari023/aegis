"""Ingest processed knowledge-base JSONL files into ChromaDB."""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

from rag.chunking import chunk_text
from rag.embeddings import Embedder
from rag.settings import (
    EMBEDDING_BATCH_SIZE,
    EMBEDDING_MODEL,
    PROCESSED_DATA_PATH,
)
from rag.vector_store import get_collection

REQUIRED_FIELDS = (
    "claim",
    "evidence",
    "source_url",
    "source_name",
    "date",
    "topic",
    "verdict",
)


def read_records(path: Path) -> list[dict]:
    files = sorted(path.glob("*.jsonl")) if path.is_dir() else [path]
    records = []
    seen_urls = set()

    if not files:
        raise ValueError(f"No JSONL files found in {path}")

    for file in files:
        with file.open(encoding="utf-8-sig") as handle:
            for line_number, line in enumerate(handle, start=1):
                if not line.strip():
                    continue

                try:
                    record = json.loads(line)
                except json.JSONDecodeError as error:
                    raise ValueError(f"{file}:{line_number}: invalid JSON") from error

                if not isinstance(record, dict):
                    raise ValueError(f"{file}:{line_number}: expected a JSON object")

                for field in REQUIRED_FIELDS:
                    value = record.get(field)
                    if not isinstance(value, str) or not value.strip():
                        raise ValueError(
                            f"{file}:{line_number}: missing or invalid {field}"
                        )

                url = record["source_url"].strip()
                if url in seen_urls:
                    raise ValueError(
                        f"{file}:{line_number}: duplicate source URL: {url}"
                    )

                seen_urls.add(url)
                record["source_url"] = url
                records.append(record)

    if not records:
        raise ValueError("No records to ingest.")

    return records


def ingest_document(record: dict, embedder: Embedder, collection) -> int:
    doc_id = hashlib.sha256(record["source_url"].encode("utf-8")).hexdigest()

    chunks = chunk_text(
        record["evidence"],
        embedder.tokenizer,
        max_tokens=embedder.max_tokens,
    )
    ids = [f"{doc_id}:{index}" for index in range(len(chunks))]

    existing = collection.get(
        where={"original_doc_id": doc_id},
        include=["metadatas"],
    )
    old_ids = set(existing["ids"])

    metadata = {
        "original_doc_id": doc_id,
        "source_name": record["source_name"],
        "source_url": record["source_url"],
        "title": record["claim"],
        "date": record["date"],
        "topic": record["topic"],
        "verdict": record["verdict"],
        "embedding_model": EMBEDDING_MODEL,
    }

    for start in range(0, len(chunks), EMBEDDING_BATCH_SIZE):
        end = min(start + EMBEDDING_BATCH_SIZE, len(chunks))
        batch = chunks[start:end]

        collection.upsert(
            ids=ids[start:end],
            documents=batch,
            embeddings=embedder.encode(batch),
            metadatas=[
                {
                    **metadata,
                    "chunk_index": index,
                    "chunk_count": len(chunks),
                }
                for index in range(start, end)
            ],
        )

    # Remove stale chunks only after all replacement batches succeed.
    stale_ids = sorted(old_ids - set(ids))
    for start in range(0, len(stale_ids), EMBEDDING_BATCH_SIZE):
        collection.delete(ids=stale_ids[start : start + EMBEDDING_BATCH_SIZE])

    return len(chunks)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input",
        type=Path,
        default=PROCESSED_DATA_PATH,
        help="A processed JSONL file or directory.",
    )
    args = parser.parse_args()

    started = time.perf_counter()
    records = read_records(args.input)
    embedder = Embedder()
    collection = get_collection()
    total_chunks = 0

    for index, record in enumerate(records, start=1):
        count = ingest_document(record, embedder, collection)
        total_chunks += count
        print(
            f"[{index}/{len(records)}] {record['claim']}: " f"{count} chunks",
            flush=True,
        )

    print(f"Documents processed: {len(records)}")
    print(f"Chunks upserted: {total_chunks}")
    print(f"Collection records: {collection.count()}")
    print(f"Elapsed seconds: {time.perf_counter() - started:.2f}")


if __name__ == "__main__":
    main()
