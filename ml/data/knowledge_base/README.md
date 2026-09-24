# Fact-Check Knowledge Base

This directory stores trusted fact-checking data for AEGIS RAG retrieval.

## Storage

- `raw/`: Original downloaded source data.
- `processed/`: Cleaned and normalized JSONL records.

## Record schema

Each processed record must contain:

```json
{
  "claim": "The fact-checkable claim",
  "verdict": "TRUE",
  "evidence": "Explanation or evidence from the source",
  "source_url": "https://example.com/article",
  "source_name": "Snopes",
  "date": "2026-09-24",
  "topic": "technology"
}
```
