# Retrieval pilot evaluation

## Scope
- Corpus: 5 WHO articles, 54 indexed chunks.
- Queries: 50 source-derived answerable questions and 10 out-of-scope questions.
- Retrieval: normalized embeddings, cosine similarity, MMR.
- Minimum similarity: 0.35.
- MMR relevance weight: 0.7.

## Results
| Metric | Result |
| --- | --- |
| MRR@10 | 1.0000 |
| Recall@5 | 1.0000 |
| Recall@10 | 1.0000 |
| Answerable-query abstention rate@5 | 0.0000 |
| Out-of-scope abstention rate@5 | 1.0000 |
| Out-of-scope abstention rate@10 | 1.0000 |

No failures were observed in this pilot.
Detailed rankings and query labels are in evaluation_results/who_pilot.json.

## Interpretation and limitations
Relevance is labeled by article URL. Any returned chunk from the relevant
article counts as a hit, even if that chunk does not answer the question.
Repeated article URLs retain their chunk-ranking positions.
Top-5 and top-10 retrieval are evaluated separately.

This is a small, source-derived pilot, not an independent held-out benchmark.
Perfect scores do not establish performance on a larger or multi-source corpus.
The similarity threshold is not a calibrated confidence score.
Broader evaluation needs independently reviewed labels, harder negatives,
additional sources, and checks that retrieved chunks contain the answer.

## FactShield handoff
Retrieved evidence is passed with NEUTRAL stance.
Similarity alone does not establish that a claim is true or false.
Distinct source URLs are counted separately from evidence chunks.
The explicit-support change in fact_shield.py requires Akhil's review.

## Integration and reproducibility
Retrieval depends on the persistent ChromaDB ingestion implementation.
Backend HTTP-client integration and merge are assigned to Rishi.
WHO extraction and full-text processing fixes currently reside in the external
Phase 0 tools directory and must be preserved in version control for reproducibility.
