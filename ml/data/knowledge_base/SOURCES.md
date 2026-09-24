# Trusted Fact-Check Sources

These sources will be used to build the AEGIS RAG knowledge base.

| Source             | Coverage                                   | Planned collection                 |
| ------------------ | ------------------------------------------ | ---------------------------------- |
| Snopes             | General misinformation and fact checks     | Public fact-check pages            |
| PolitiFact         | Political claims and Truth-O-Meter ratings | Public fact-check pages            |
| Reuters Fact Check | News-related claims                        | Public fact-check pages            |
| WHO/CDC            | Health misinformation                      | Public health guidance and debunks |
| Full Fact          | UK and international claims                | Public fact-check pages            |
| AFP Fact Check     | International misinformation               | Public fact-check pages            |

## Processing rules

- Preserve the original source URL.
- Store original downloads in `raw/`.
- Store normalized JSONL records in `processed/`.
- Normalize verdicts to `TRUE`, `FALSE`, `PARTIALLY_TRUE`, or `UNVERIFIED`.
- Assign one topic per record.
- Remove duplicates.
- Do not invent claims, evidence, or verdicts.
- Respect robots.txt, rate limits, copyright, and website terms.
- Use public datasets or manually collected metadata when automated scraping is not permitted.

## Target

Collect at least 10,000 verified fact-check records across multiple sources and topics.
