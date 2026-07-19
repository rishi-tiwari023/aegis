# Phase 0 Knowledge-Base Collection Report

## Purpose

This knowledge base provides trusted reference material for AEGIS fact verification and counter-narrative generation.

## Standard Record Schema

Each processed JSONL record contains:

```json
{
  "claim": "string",
  "verdict": "TRUE | FALSE | PARTIALLY_TRUE | UNVERIFIED",
  "evidence": "string",
  "source_url": "string",
  "source_name": "string",
  "date": "YYYY-MM-DD",
  "topic": "string"
}
```

## Sources

| Source             | Status                | Records collected |
| ------------------ | --------------------- | ----------------- |
| Snopes             | Accessible            | 1                 |
| PolitiFact         | Accessible            | 1                 |
| Full Fact          | Accessible            | 5                 |
| WHO/CDC references | Accessible            | 5                 |
| Reuters Fact Check | Blocked with HTTP 401 | 0                 |
| AFP Fact Check     | Blocked with HTTP 403 | 0                 |

## Current Dataset

- Total processed records: 12
- Valid records: 12
- Invalid records: 0
- Duplicate source URLs: 0
- Raw data directory: `ai/data/knowledge_base/raw/`
- Processed data directory: `ai/data/knowledge_base/processed/`

## Processing Rules

1. Normalize whitespace.
2. Repair common encoding artifacts.
3. Normalize verdict labels.
4. Remove duplicate records by `source_url`.
5. Remove records without a claim or source URL.
6. Limit evidence length to prevent oversized records.
7. Validate all required schema fields.

## Collection Method

The source-specific scrapers use:

- Python `requests`
- BeautifulSoup HTML parsing
- JSON-LD metadata extraction
- Open Graph metadata fallback
- Respectful request delays
- Source URL tracking through `source_urls.txt`

## Access Limitations

Reuters Fact Check returned HTTP 401 and AFP Fact Check returned HTTP 403 for automated requests. These restrictions were not bypassed. Their scraper modules remain available for approved or manually downloaded source material.

## Data and Copyright Policy

Generated article text is kept locally for development and validation. Full third-party article bodies should not be committed to the public repository unless licensing permits redistribution.

## Quality Status

The current 12-record sample passed validation. It is suitable for testing the ingestion and validation pipeline, but it is not yet large enough for final retrieval evaluation.

## Remaining Work

- Expand the dataset using permitted sources or licensed datasets.
- Increase the number of records toward the project target.
- Review verdict accuracy manually.
- Add topic and source-balance statistics.
- Run retrieval evaluation after ingestion into ChromaDB.
