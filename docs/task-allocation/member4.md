# Member 4 - Akhil Pandey

**Roll No:** `2301641540023` · **Branch:** CS-DS-A (Data Science)
**Primary Role:** Feature Engineering, GNN Visualization, Model Evaluation

---

## Phase 0 - Foundation & Research `May 24 - Jun 7` _(2 weeks)_

| # | Task | Details |
|:--|:-----|:--------|
| 1 | Literature review & model benchmarking | Survey RoBERTa, T5, DeBERTa for detection accuracy; summarize SOTA benchmarks |

### TODO - Task 1: Literature review & model benchmarking

- [ ] Collect and read >= 10 relevant research papers:
  - [ ] "Attention Is All You Need" (Vaswani et al.) - Transformer architecture foundation
  - [ ] "RoBERTa: A Robustly Optimized BERT Pretraining Approach" (Liu et al.)
  - [ ] "DeBERTa: Decoding-enhanced BERT with Disentangled Attention" (He et al.)
  - [ ] "Exploring the Limits of Transfer Learning with T5" (Raffel et al.)
  - [ ] Papers on AI-generated text detection (DetectGPT, GLTR, GPTZero methodology)
  - [ ] Papers on stylometric analysis for authorship attribution
  - [ ] Papers on GNN for misinformation detection and network analysis
- [ ] Build benchmark comparison table:
  - [ ] Columns: Model, Parameters, Accuracy, F1, Inference Latency, VRAM Usage
  - [ ] Test each candidate model on a small sample of the Phase 0 dataset
  - [ ] Note: use Hugging Face model cards for reported metrics where direct testing isn't feasible
- [ ] Summarize stylometric features from prior work:
  - [ ] List all features mentioned in detection papers (entropy, perplexity, burstiness, etc.)
  - [ ] Note which features are most discriminative based on reported results
- [ ] Write recommendation report:
  - [ ] Primary model recommendation with justification (accuracy vs latency tradeoff)
  - [ ] Feature engineering strategy: which stylometric features to implement
  - [ ] Risk analysis: potential failure modes and mitigation strategies
- [ ] Save deliverables under `docs/research/literature-review.md`

---

## Phase 1 - Detection Core `Jun 8 - Jul 12` _(5 weeks)_

| # | Task | Details |
|:--|:-----|:--------|
| 1 | Fine-tune RoBERTa/DeBERTa classifier | Co-work with Member 2: Model training, hyperparameter search, validation |
| 2 | Stylometric feature extraction pipeline | Entropy, token probability, perplexity, burstiness, vocabulary richness features |

### TODO - Task 1: Fine-tune RoBERTa/DeBERTa classifier (co-work with Member 2)

- [ ] Set up the training environment on your machine:
  - [ ] Verify GPU access (CUDA toolkit, PyTorch GPU support)
  - [ ] Install Hugging Face Transformers, Datasets, Accelerate
- [ ] Co-work with Member 2 on training:
  - [ ] Member 2 leads RoBERTa training; Member 4 leads DeBERTa training (parallel experiments)
  - [ ] Use the same dataset splits and evaluation protocol for fair comparison
- [ ] Run DeBERTa experiments:
  - [ ] Load `microsoft/deberta-v3-base` from Hugging Face
  - [ ] Hyperparameter grid: lr [1e-5, 2e-5, 5e-5], batch_size [16, 32], epochs [3, 5]
  - [ ] Track training loss, validation loss, accuracy per epoch
- [ ] Compare results with Member 2's RoBERTa experiments:
  - [ ] Create comparison table: RoBERTa vs DeBERTa on all metrics
  - [ ] Jointly decide on the final model for the detection pipeline
- [ ] Document all experiment results: hyperparameters, metrics, training curves

### TODO - Task 2: Stylometric feature extraction pipeline

- [ ] Implement stylometric feature extraction module (`ml/features/stylometry.py`):
  - [ ] **Entropy**: Shannon entropy of character/token distributions
    - [ ] Character-level entropy, word-level entropy, bigram entropy
  - [ ] **Perplexity**: compute text perplexity using a reference language model (GPT-2 as baseline)
    - [ ] Use Hugging Face `GPT2LMHeadModel` for log-probability computation
    - [ ] Perplexity = exp(avg negative log-likelihood)
  - [ ] **Burstiness**: measure variance in word frequency patterns
    - [ ] Burstiness score = (std - mean) / (std + mean) of inter-arrival times
  - [ ] **Vocabulary richness**: TTR (Type-Token Ratio), Hapax Legomena ratio, Yule's K
  - [ ] **Token probability statistics**: mean, std, min, max of per-token probabilities
- [ ] Build the feature extraction pipeline:
  - [ ] Input: raw text string
  - [ ] Output: `{ entropy: float, perplexity: float, burstiness: float, vocab_richness: float, avg_token_prob: float, ... }`
  - [ ] Make it callable as: `features = extract_stylometric_features(text)`
- [ ] Run feature analysis on the full dataset:
  - [ ] Extract features for all training samples (AI and Human)
  - [ ] Compute feature distributions: mean, std, histograms for each class
  - [ ] Correlation analysis: which features correlate most with the AI/Human label
  - [ ] Feature importance ranking using mutual information or chi-squared test
- [ ] Integrate stylometric features with the classifier:
  - [ ] Option A: Concatenate features with [CLS] token embedding before classification head
  - [ ] Option B: Use features as a separate classifier and ensemble with transformer model
  - [ ] Evaluate: does adding features improve accuracy over transformer-only baseline?
- [ ] Write feature documentation: what each feature measures, expected ranges, and interpretation

---

## Phase 2 - RAG Fact-Verification & Counter-Narratives `Jul 13 - Aug 9` _(4 weeks)_

| # | Task | Details |
|:--|:-----|:--------|
| 1 | RAG retrieval pipeline | Co-work with Member 3: Query processing -> retrieve relevant documents -> ranking |
| 2 | Fact-Shield report generation | Structured output: claim vs evidence vs verdict with confidence scores |

### TODO - Task 1: RAG retrieval pipeline (co-work with Member 3)

- [ ] Implement query preprocessing module (`rag/query_processor.py`):
  - [ ] Clean input query: normalize whitespace, remove special characters
  - [ ] Query expansion: generate alternate phrasings using synonym substitution
  - [ ] Claim extraction: if input contains multiple claims, split into individual claims
- [ ] Implement embedding-based retrieval:
  - [ ] Embed the query using the same Sentence-Transformer model as the knowledge base
  - [ ] Search ChromaDB for top-K similar chunks (K=10 for initial retrieval)
- [ ] Implement re-ranking module (`rag/reranker.py`):
  - [ ] Load cross-encoder model: `cross-encoder/ms-marco-MiniLM-L-6-v2`
  - [ ] Re-rank top-K retrieved chunks by relevance to the original query
  - [ ] Return top-5 most relevant chunks after re-ranking
- [ ] Co-work with Member 3: test the full retrieval pipeline end-to-end
  - [ ] Member 3 handles ChromaDB setup and initial retrieval
  - [ ] Member 4 handles query processing and re-ranking
  - [ ] Integrate both modules and test on sample queries

### TODO - Task 2: Fact-Shield report generation

- [ ] Design the Fact-Shield report format:
  ```
  {
    claim: str,                    // the original claim being verified
    evidence: [{
      text: str,                   // relevant evidence text
      source: str,                 // source name (Snopes, PolitiFact, etc.)
      source_url: str,             // link to original source
      relevance_score: float       // how relevant this evidence is to the claim
    }],
    verdict: str,                  // TRUE | FALSE | PARTIALLY_TRUE | UNVERIFIED
    confidence: float,             // 0.0 to 1.0
    reasoning: str,                // explanation of how the verdict was reached
    sources_consulted: int         // number of sources checked
  }
  ```
- [ ] Implement Fact-Shield report generator (`rag/fact_shield.py`):
  - [ ] Input: claim text + retrieved evidence chunks from RAG pipeline
  - [ ] Verdict determination logic:
    - [ ] If multiple sources contradict the claim -> FALSE (high confidence)
    - [ ] If multiple sources support the claim -> TRUE (high confidence)
    - [ ] If sources are mixed -> PARTIALLY_TRUE (medium confidence)
    - [ ] If no relevant sources found -> UNVERIFIED (low confidence)
  - [ ] Generate human-readable reasoning text explaining the verdict
- [ ] Implement confidence scoring:
  - [ ] Based on: number of supporting sources, relevance scores, source credibility
  - [ ] Higher confidence when multiple independent sources agree
- [ ] Handle edge cases:
  - [ ] Ambiguous claims: flag as "requires human review"
  - [ ] Multi-claim inputs: split and generate separate reports per claim
  - [ ] Insufficient evidence: clearly state "not enough evidence to verify"
  - [ ] Time-sensitive claims: note if evidence may be outdated
- [ ] Evaluate on curated fact-check test set:
  - [ ] Compare generated verdicts against ground truth labels
  - [ ] Compute verdict accuracy, precision, recall per verdict class
  - [ ] Identify systematic errors and improve logic

---

## Phase 3 - Agentic Monitoring System `Aug 10 - Sep 6` _(4 weeks)_

| # | Task | Details |
|:--|:-----|:--------|
| 1 | Real-time risk scoring pipeline | Continuous scoring of incoming data packets from agent connectors |

### TODO - Task 1: Real-time risk scoring pipeline

- [ ] Design the composite risk scoring formula:
  - [ ] Inputs: detection_score (0-1), intent_label (Phishing/Propaganda/Neutral), stylometric_features (dict)
  - [ ] Weights: configurable via config file (default: detection 0.5, intent 0.3, stylometric 0.2)
  - [ ] Composite score = weighted_sum(normalized_inputs) scaled to 0-100
- [ ] Implement risk scoring engine (`ml/scoring/risk_engine.py`):
  - [ ] `score(text: str) -> RiskScore` - runs full pipeline and returns composite score
  - [ ] `score_batch(texts: list[str]) -> list[RiskScore]` - batch scoring for efficiency
  - [ ] Output: `{ composite_score: int, severity: str, detection_score: float, intent: str, stylometric_summary: dict }`
- [ ] Define severity bands:
  - [ ] LOW: 0-29 (minimal concern, log only)
  - [ ] MEDIUM: 30-69 (flag for review)
  - [ ] HIGH: 70-89 (alert analysts)
  - [ ] CRITICAL: 90-100 (immediate action required)
- [ ] Optimize for streaming performance:
  - [ ] Pre-load all models (detection, intent, feature extractors) at startup
  - [ ] Use model caching to avoid redundant loads
  - [ ] Implement async scoring to handle concurrent requests
  - [ ] Target latency: < 2 seconds per text for the full scoring pipeline
- [ ] Integrate with LangGraph Risk Agent:
  - [ ] The Risk Agent calls `score(text)` when it receives data from the Observer Agent
  - [ ] Risk Agent uses the severity band to decide routing (archive / flag / alert)
- [ ] Run performance benchmarks:
  - [ ] Throughput: items scored per second (target: >= 10 items/sec)
  - [ ] Latency: measure p50, p95, p99 latencies on 1K test items
  - [ ] Memory usage: peak memory during batch processing
  - [ ] Document benchmarks in `docs/benchmarks/scoring-performance.md`

---

## Phase 4 - Dashboard & Integration `Sep 7 - Sep 27` _(3 weeks)_

| # | Task | Details |
|:--|:-----|:--------|
| 1 | GNN-based propagation chain visualization | Graph view of narrative spread & actor clusters using GNN-derived data |

### TODO - Task 1: GNN-based propagation chain visualization

- [ ] Set up GNN framework:
  - [ ] Install PyTorch Geometric (or DGL as alternative)
  - [ ] Verify GPU compatibility for graph neural network training
- [ ] Design the propagation graph data model:
  - [ ] **Nodes**: each piece of content (tweet, message, post)
    - [ ] Node features: content embedding (from Sentence-Transformers), timestamp, platform, author_id, risk_score
  - [ ] **Edges**: relationships between content pieces
    - [ ] Edge types: REPOST, REPLY, QUOTE, SIMILAR_CONTENT
    - [ ] Edge features: time_delta (how quickly it spread), platform (same/cross-platform)
- [ ] Build graph construction pipeline (`ml/gnn/graph_builder.py`):
  - [ ] Input: list of threat events from MongoDB
  - [ ] Process: identify relationships, construct node/edge feature matrices
  - [ ] Output: PyTorch Geometric `Data` object ready for GNN inference
- [ ] Implement GNN model for community detection (`ml/gnn/model.py`):
  - [ ] Architecture: 2-3 layer Graph Attention Network (GAT) or GraphSAGE
  - [ ] Task: node classification (coordinated vs organic) or link prediction
  - [ ] Training: use labeled data or self-supervised objectives
- [ ] Implement community detection:
  - [ ] Use GNN embeddings + clustering (DBSCAN or Louvain) to identify coordinated actor groups
  - [ ] Output: cluster labels per node, cluster size, cluster characteristics
- [ ] Create graph data export API:
  - [ ] `GET /api/v1/graph/propagation` - returns nodes and edges in JSON format for frontend visualization
  - [ ] Format compatible with D3.js force-directed graph:
    ```
    {
      nodes: [{ id, label, risk_score, platform, cluster_id, x?, y? }],
      edges: [{ source, target, type, weight }]
    }
    ```
  - [ ] Add filtering: by time range, platform, minimum risk score
- [ ] Co-work with Member 5: test the graph visualization in the React dashboard
  - [ ] Provide sample graph data for frontend development
  - [ ] Iterate on data format based on D3.js requirements
  - [ ] Verify interactive features: zoom, pan, node hover, cluster highlighting

---

## Phase 5 - Testing, Documentation & Submission `Sep 28 - Oct 31` _(5 weeks)_

| # | Task | Details |
|:--|:-----|:--------|
| 1 | Unit & integration testing | Co-work with Member 1: pytest for ML pipeline, feature extraction, scoring engine |
| 2 | Model evaluation report (precision, recall, F1) | Co-work with Member 2: Benchmark AEGIS against GPTZero, OpenAI detector |
| 3 | Demo preparation & dry runs | End-to-end demo walkthrough with all team members |

### TODO - Task 1: Unit & integration testing (co-work with Member 1)

- [ ] Write unit tests for stylometric feature extraction:
  - [ ] Test each feature function independently with known inputs
  - [ ] Test edge cases: empty text, single word, very long text, non-English text
  - [ ] Verify feature values are within expected ranges
- [ ] Write unit tests for risk scoring engine:
  - [ ] Test composite score calculation with fixed inputs
  - [ ] Test severity band assignment at boundary values (29, 30, 69, 70, 89, 90)
  - [ ] Test batch scoring correctness and consistency
- [ ] Write unit tests for Fact-Shield report generator:
  - [ ] Test verdict logic with mock evidence
  - [ ] Test edge case handling (no evidence, conflicting evidence)
- [ ] Write integration tests for the full ML pipeline:
  - [ ] Text input -> feature extraction -> detection -> scoring -> report
  - [ ] Verify end-to-end data flow and response format
- [ ] Co-work with Member 1 on API integration tests:
  - [ ] Member 1 tests API endpoints; Member 4 tests the underlying ML logic
  - [ ] Ensure consistent behavior between API tests and direct ML tests

### TODO - Task 2: Model evaluation report (co-work with Member 2)

- [ ] Co-work with Member 2 on the comprehensive evaluation:
  - [ ] Member 2 handles detection model evaluation; Member 4 handles stylometric and scoring evaluation
  - [ ] Jointly write the evaluation report
- [ ] Conduct ablation study:
  - [ ] Experiment 1: Transformer-only vs Transformer + stylometric features
  - [ ] Experiment 2: Single-task (detection only) vs Multi-task (detection + intent)
  - [ ] Experiment 3: Effect of dataset size (10K, 25K, 50K samples)
- [ ] Conduct cross-dataset generalization study:
  - [ ] Train on GPT-4 + Human -> test on Claude + Human (does it generalize across models?)
  - [ ] Train on one domain (news) -> test on another (social media)
- [ ] Compile all results into a unified evaluation section for the final project report

### TODO - Task 3: Demo preparation & dry runs

- [ ] Prepare ML/scoring-specific demo content:
  - [ ] Show real-time risk scoring on live data (or simulated stream)
  - [ ] Show GNN propagation graph with interactive exploration
  - [ ] Show Fact-Shield report generation with evidence trail
- [ ] Run 2-3 dry runs with the full team, identify and fix issues
- [ ] Prepare fallback: pre-computed GNN graphs and scoring results in case of live failure

---

## Summary of Key Responsibilities

```
Phase 0 > Literature review & model benchmarking
Phase 1 > Co-train RoBERTa/DeBERTa, stylometric feature extraction pipeline
Phase 2 > RAG retrieval pipeline (with Member 3), Fact-Shield report generation
Phase 3 > Real-time risk scoring pipeline
Phase 4 > GNN-based propagation chain visualization
Phase 5 > Testing (ML pipeline), model evaluation report
```
