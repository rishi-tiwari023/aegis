# Member 3 - Aaryan Pathak

**Roll No:** `2301641550002` · **Branch:** CS-IOT-A (Internet of Things)
**Primary Role:** RAG Pipeline, Vector DB, XAI, Documentation

---

## Phase 0 - Foundation & Research `May 24 - Jun 7` _(2 weeks)_

| # | Task | Details |
|:--|:-----|:--------|
| 1 | Dataset collection & curation (AI vs Human text) | Co-work with Member 2: Collect and label training datasets from multiple sources |
| 2 | RAG knowledge-base sourcing | Identify & collect trusted fact-check datasets (Snopes, PolitiFact, Reuters Fact Check, WHO) |

### TODO - Task 1: Dataset collection & curation (co-work with Member 2)

- [ ] Focus on diversity of human-written sources:
  - [ ] Collect news articles from AP, Reuters, BBC (varied writing styles)
  - [ ] Collect blog posts, opinion pieces, and informal writing samples
  - [ ] Collect academic/technical writing samples from arXiv abstracts, Wikipedia
- [ ] Ensure topic coverage across domains:
  - [ ] Politics, health, technology, finance, social issues, science
  - [ ] Each domain should have balanced AI vs Human samples
- [ ] Label validation:
  - [ ] Cross-check 500+ randomly sampled labels for correctness
  - [ ] Flag and resolve ambiguous cases with Member 2
- [ ] Deliver source-diversity report to Member 2 for final dataset merge

### TODO - Task 2: RAG knowledge-base sourcing

- [ ] Identify trusted fact-check data sources:
  - [ ] Snopes (claim + verdict + evidence articles)
  - [ ] PolitiFact (rated claims with Truth-O-Meter ratings)
  - [ ] Reuters Fact Check (news-based fact checks)
  - [ ] WHO/CDC (health-related misinformation debunks)
  - [ ] Full Fact, AFP Fact Check (international coverage)
- [ ] Write data scraping/download scripts for each source:
  - [ ] `scripts/scrape_snopes.py` - scrape claims, verdicts, and evidence text
  - [ ] `scripts/scrape_politifact.py` - scrape rated claims with full context
  - [ ] `scripts/scrape_reuters.py` - scrape fact-check articles
  - [ ] Respect robots.txt and rate limits; use delays between requests
- [ ] Standardize the knowledge-base format:
  - [ ] Schema: `{ claim: str, verdict: str, evidence: str, source_url: str, source_name: str, date: str, topic: str }`
  - [ ] Normalize verdicts to common scale: TRUE, FALSE, PARTIALLY_TRUE, UNVERIFIED
- [ ] Collect >= 10K verified articles/claims across all sources
- [ ] Store raw data under `ml/data/knowledge_base/raw/` and processed data under `ml/data/knowledge_base/processed/`
- [ ] Write documentation: sourcing methodology, data quality criteria, update frequency plan

---

## Phase 1 - Detection Core `Jun 8 - Jul 12` _(5 weeks)_

| # | Task | Details |
|:--|:-----|:--------|
| 1 | Explainability (XAI) layer | SHAP/LIME explanations for risk scores; feature importance visualization |

### TODO - Task 1: Explainability (XAI) layer

- [ ] Research XAI techniques for transformer models:
  - [ ] SHAP (SHapley Additive exPlanations): token-level attribution for text classifiers
  - [ ] LIME (Local Interpretable Model-agnostic Explanations): perturbation-based local explanations
  - [ ] Integrated Gradients: gradient-based attribution (alternative/supplementary)
- [ ] Install and configure XAI libraries:
  - [ ] `shap` (SHAP library with transformer support)
  - [ ] `lime` (LIME library with text explainer)
- [ ] Implement XAI module (`ml/explainability/xai.py`):
  - [ ] `explain_with_shap(text, model)` - returns token-level SHAP values
  - [ ] `explain_with_lime(text, model)` - returns LIME feature importances
  - [ ] `generate_explanation(text, model, method="shap")` - unified interface
- [ ] Design the explanation output format:
  ```
  {
    highlighted_tokens: [{ token: str, importance: float, direction: "ai" | "human" }],
    feature_importances: [{ feature: str, value: float }],
    explanation_text: str  // human-readable summary
  }
  ```
- [ ] Build human-readable explanation text generator:
  - [ ] Template-based: "The word '{token}' in position {pos} strongly indicates AI generation"
  - [ ] Summarize top-3 most influential tokens/phrases
  - [ ] Include overall confidence reasoning: "High entropy across the text suggests synthetic origin"
- [ ] Optimize XAI performance:
  - [ ] SHAP can be slow on long texts; implement text truncation or sampling strategies
  - [ ] Cache explanations for repeated queries
  - [ ] Benchmark explanation generation time (target < 5s per text)
- [ ] Write unit tests:
  - [ ] Test that explanations are consistent for the same input across multiple runs
  - [ ] Test that known AI-generated text highlights expected patterns
  - [ ] Test edge cases: very short text, very long text, non-English text

---

## Phase 2 - RAG Fact-Verification & Counter-Narratives `Jul 13 - Aug 9` _(4 weeks)_

| # | Task | Details |
|:--|:-----|:--------|
| 1 | ChromaDB vector store setup & ingestion | Embed trusted sources into ChromaDB vector database using Sentence-Transformers |
| 2 | RAG retrieval pipeline | Co-work with Member 4: Query -> retrieve relevant docs -> generate structured report |

### TODO - Task 1: ChromaDB vector store setup & ingestion

- [ ] Set up ChromaDB instance:
  - [ ] Install ChromaDB (pip install chromadb) and configure persistent storage
  - [ ] Create a collection named `fact_check_knowledge_base` with cosine similarity metric
  - [ ] Configure the embedding function: Sentence-Transformers `all-MiniLM-L6-v2`
- [ ] Design document chunking strategy:
  - [ ] Chunk size: 512 tokens (balancing context preservation vs retrieval precision)
  - [ ] Overlap: 50 tokens (ensure no information is lost at chunk boundaries)
  - [ ] Add metadata per chunk: source_name, original_doc_id, chunk_index, topic, verdict
- [ ] Build ingestion pipeline (`rag/ingest.py`):
  - [ ] Read processed knowledge-base files from Phase 0
  - [ ] Chunk each document using the defined strategy
  - [ ] Compute embeddings using Sentence-Transformers
  - [ ] Upsert chunks into ChromaDB with metadata
  - [ ] Log ingestion progress: total docs, total chunks, time taken
- [ ] Validate ingestion:
  - [ ] Query with known claims and verify relevant chunks are returned
  - [ ] Check embedding dimensionality and collection stats
  - [ ] Spot-check 20+ random chunks for correctness (content, metadata)
- [ ] Write a re-ingestion script for updating the knowledge base with new sources

### TODO - Task 2: RAG retrieval pipeline

- [ ] Implement retrieval module (`rag/retrieval.py`):
  - [ ] `retrieve(query: str, top_k: int = 5)` - embed query -> search ChromaDB -> return ranked results
  - [ ] Return format: `[{ content: str, metadata: dict, score: float }]`
- [ ] Implement query preprocessing:
  - [ ] Clean and normalize query text (lowercase, strip punctuation)
  - [ ] Optional: query expansion (add synonyms or rephrase for better recall)
- [ ] Implement re-ranking (improve precision after initial retrieval):
  - [ ] Option A: Cross-encoder re-ranking (using `cross-encoder/ms-marco-MiniLM-L-6-v2`)
  - [ ] Option B: MMR (Maximal Marginal Relevance) to diversify results
- [ ] Co-work with Member 4: connect retrieval output to the Fact-Shield report generator
  - [ ] Define the handoff format: what fields Member 4's module expects
  - [ ] Test the integrated pipeline: query -> retrieval -> Fact-Shield report
- [ ] Evaluate retrieval quality:
  - [ ] Create 50+ test queries with known relevant documents (ground truth)
  - [ ] Compute MRR (Mean Reciprocal Rank), Recall@5, Recall@10
  - [ ] Identify failure cases and tune (embedding model, chunk size, top_k)
- [ ] Add fallback handling: what happens when no relevant documents are found (return "insufficient evidence")

---

## Phase 3 - Agentic Monitoring System `Aug 10 - Sep 6` _(4 weeks)_

| # | Task | Details |
|:--|:-----|:--------|
| 1 | Forensic attribution & model fingerprinting | Co-work with Member 2: Stylometry + embedding similarity for model-family identification |

### TODO - Task 1: Forensic attribution & model fingerprinting (stylometric focus)

- [ ] Build stylometric feature extraction library (`ml/forensics/stylometry.py`):
  - [ ] **Vocabulary richness**: Type-Token Ratio (TTR), Hapax Legomena ratio, Yule's K
  - [ ] **POS tag distributions**: frequency of nouns, verbs, adjectives, adverbs using spaCy
  - [ ] **Sentence structure**: avg sentence length, sentence length variance, max/min sentence length
  - [ ] **Punctuation patterns**: comma frequency, semicolon usage, exclamation/question ratios
  - [ ] **Function word usage**: distribution of common function words (the, is, and, etc.)
  - [ ] **Readability scores**: Flesch-Kincaid, Coleman-Liau, Automated Readability Index
- [ ] Extract stylometric features for known model outputs:
  - [ ] Run the feature extractor on 1K+ samples from GPT-4, Claude, LLaMA 3, and human text
  - [ ] Compute mean and standard deviation of each feature per model family
  - [ ] Store as reference profiles under `ml/forensics/profiles/`
- [ ] Build embedding-based fingerprint database:
  - [ ] Compute Sentence-Transformer embeddings for reference model outputs
  - [ ] Store average embedding vectors per model family
  - [ ] Implement cosine similarity comparison function
- [ ] Implement the fingerprinting pipeline:
  - [ ] Input: unknown text -> extract stylometric features + compute embedding
  - [ ] Compare against all model profiles (stylometric distance + embedding similarity)
  - [ ] Combine scores with weighted fusion -> output ranked attribution with confidence
- [ ] Co-work with Member 2: merge stylometric approach (Member 3) with token probability analysis (Member 2)
- [ ] Evaluate fingerprinting accuracy:
  - [ ] Run on labeled test set, compute per-model precision/recall
  - [ ] Test on adversarial cases: paraphrased AI text, human-polished AI text
  - [ ] Write accuracy report for inclusion in final project report

---

## Phase 4 - Dashboard & Integration `Sep 7 - Sep 27` _(3 weeks)_

| # | Task | Details |
|:--|:-----|:--------|
| 1 | Heatmap & temporal trend charts | Co-work with Member 5: D3.js / Recharts visualizations for threat trends |

### TODO - Task 1: Heatmap & temporal trend charts (backend data support)

- [ ] Design data aggregation endpoints for the dashboard:
  - [ ] `GET /api/v1/dashboard/heatmap` - returns threat distribution data (by topic or geographic region)
  - [ ] `GET /api/v1/dashboard/trends` - returns time-series threat data (configurable granularity)
  - [ ] `GET /api/v1/dashboard/stats` - returns aggregate statistics (total, avg risk, distribution)
- [ ] Implement MongoDB aggregation pipelines:
  - [ ] Heatmap data: group threats by topic/category, count occurrences, compute avg risk per group
  - [ ] Temporal trends: group threats by time bucket (hour/day/week), count per bucket
  - [ ] Distribution: count threats per risk severity band (Low/Medium/High/Critical)
- [ ] Add query parameters for filtering:
  - [ ] Date range: `?from=2026-09-01&to=2026-09-15`
  - [ ] Source filter: `?source=telegram,twitter`
  - [ ] Granularity: `?granularity=hour|day|week`
- [ ] Co-work with Member 5: provide sample response data for frontend chart development
  - [ ] Share JSON response schemas and example payloads
  - [ ] Iterate on data format based on charting library requirements (Recharts expects specific shapes)
- [ ] Optimize query performance:
  - [ ] Add appropriate MongoDB indexes for aggregation queries
  - [ ] Implement response caching for expensive aggregations (TTL 5 min)
- [ ] Write tests for aggregation endpoints with seeded test data

---

## Phase 5 - Testing, Documentation & Submission `Sep 28 - Oct 31` _(5 weeks)_

| # | Task | Details |
|:--|:-----|:--------|
| 1 | User documentation & API docs | Setup guide, API reference (OpenAPI), architecture docs |
| 2 | Final project report & presentation | Co-work with Member 5: Synopsis, results compilation, demo video |
| 3 | Demo preparation & dry runs | End-to-end demo walkthrough with all team members |

### TODO - Task 1: User documentation & API docs

- [ ] Write installation guide (`docs/setup/installation.md`):
  - [ ] Prerequisites: Python 3.10+, Node.js 18+, Docker, Git
  - [ ] Step-by-step setup: clone repo, install dependencies, configure .env, run Docker services
  - [ ] Troubleshooting: common issues and fixes
- [ ] Write API reference documentation:
  - [ ] Export OpenAPI spec from FastAPI and host via Swagger UI
  - [ ] Add detailed descriptions for each endpoint: purpose, authentication, request/response schemas
  - [ ] Include example curl commands and Python SDK usage
- [ ] Write architecture documentation (`docs/architecture.md`):
  - [ ] High-level system architecture diagram (Mermaid)
  - [ ] Component interaction diagram: frontend -> API -> ML models -> databases
  - [ ] Data flow diagram: text input -> detection -> verification -> monitoring -> dashboard
  - [ ] Technology stack justification: why FastAPI, why ChromaDB, why LangGraph
- [ ] Write configuration guide (`docs/setup/configuration.md`):
  - [ ] All environment variables with descriptions and defaults
  - [ ] Alert threshold configuration
  - [ ] Connector setup (API keys for Telegram, Twitter)

### TODO - Task 2: Final project report & presentation

- [ ] Co-work with Member 5 to compile the final project report:
  - [ ] Write sections: Introduction, Problem Statement, Literature Survey, Methodology
  - [ ] Collect results from Member 2/4 for the Results & Evaluation section
  - [ ] Write Feasibility Study section (update from synopsis with actual findings)
  - [ ] Write Conclusion and Future Work sections
- [ ] Format report per university guidelines (Times New Roman, 12pt, justified, single-spaced)
- [ ] Create system architecture diagrams and data flow diagrams for the report
- [ ] Proofread and cross-reference all sections for consistency

### TODO - Task 3: Demo preparation & dry runs

- [ ] Write the demo video script:
  - [ ] Scene-by-scene breakdown: what to show, what to narrate
  - [ ] Target duration: 5-7 minutes
- [ ] Record demo video using OBS or screen recording tool
- [ ] Edit video: add title cards, captions, transitions
- [ ] Run 2-3 dry runs of the live demo with all members
- [ ] Prepare backup materials: screenshots, pre-recorded clips, exported results

---

## Summary of Key Responsibilities

```
Phase 0 > Dataset co-curation, RAG knowledge-base sourcing
Phase 1 > Explainability (XAI) layer - SHAP/LIME
Phase 2 > ChromaDB setup & ingestion, RAG retrieval pipeline
Phase 3 > Forensic attribution & model fingerprinting (with Member 2)
Phase 4 > Heatmap & temporal trend chart data (with Member 5)
Phase 5 > Documentation, project report, presentation
```
