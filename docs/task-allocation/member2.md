# Member 2 - Aditya Pratap Singh

**Roll No:** `2301641540014` · **Branch:** CS-DS-A (Data Science)
**Primary Role:** ML Model Training, Fine-Tuning, Forensic Attribution

---

## Phase 0 - Foundation & Research `May 24 - Jun 7` _(2 weeks)_

| # | Task | Details |
|:--|:-----|:--------|
| 1 | Dataset collection & curation (AI vs Human text) | Co-work with Member 3: Collect Deepfake Text dataset, OpenWebText, GPT-4/Claude/LLaMA outputs |

### TODO - Task 1: Dataset collection & curation

- [ ] Identify and download open-source datasets:
  - [ ] Deepfake Text dataset (AI-generated samples from multiple models)
  - [ ] OpenWebText / WebText (human-written baseline corpus)
  - [ ] HC3 (Human ChatGPT Comparison Corpus)
- [ ] Generate fresh AI samples using API access:
  - [ ] GPT-4 outputs: generate 5K+ samples across topics (news, opinion, technical, informal)
  - [ ] Claude outputs: generate 5K+ samples with varied prompts
  - [ ] LLaMA 3 outputs: generate 5K+ samples using local inference
- [ ] Label all samples: `{ text, label: "ai" | "human", source_model, topic, generation_date }`
- [ ] Clean and preprocess data:
  - [ ] Remove duplicates (exact match + near-duplicate detection using MinHash)
  - [ ] Strip metadata artifacts, formatting tags, and encoding errors
  - [ ] Normalize whitespace and punctuation
- [ ] Balance the dataset: ensure equal representation of AI vs Human samples (target >= 50K total)
- [ ] Split dataset: 80% train / 10% validation / 10% test (stratified by source model and topic)
- [ ] Save in standardized format: Parquet files under `ml/data/train/`, `ml/data/val/`, `ml/data/test/`
- [ ] Write dataset card (`ml/data/README.md`): sources, statistics, label distribution, known biases
- [ ] Co-review dataset quality with Member 3 (check for label errors, class imbalance)

---

## Phase 1 - Detection Core `Jun 8 - Jul 12` _(5 weeks)_

| # | Task | Details |
|:--|:-----|:--------|
| 1 | Fine-tune RoBERTa/DeBERTa classifier | Co-work with Member 4: Binary classification (AI-generated vs Human), hyperparameter tuning |
| 2 | Intent classifier (Phishing / Propaganda / Neutral) | Multi-label classification head on top of the detection backbone |

### TODO - Task 1: Fine-tune RoBERTa/DeBERTa classifier

- [ ] Set up training infrastructure:
  - [ ] Create training script `ml/training/train_detector.py` with CLI args (model_name, lr, batch_size, epochs)
  - [ ] Configure PyTorch + Hugging Face Transformers + Accelerate for training
  - [ ] Set up Weights & Biases (wandb) or TensorBoard for experiment tracking
- [ ] Load pre-trained model from Hugging Face Hub:
  - [ ] Primary: `roberta-base` or `roberta-large`
  - [ ] Secondary: `microsoft/deberta-v3-base` (for comparison)
- [ ] Tokenize dataset using model's tokenizer (max_length=512, padding, truncation)
- [ ] Train binary classifier (AI vs Human):
  - [ ] Add classification head on top of [CLS] token output
  - [ ] Train with AdamW optimizer, linear warmup scheduler
  - [ ] Hyperparameter search: learning rates [1e-5, 2e-5, 3e-5], batch sizes [16, 32], epochs [3, 5, 10]
- [ ] Co-work with Member 4: compare RoBERTa vs DeBERTa results, pick the best performing model
- [ ] Evaluate on test set: compute accuracy, precision, recall, F1, ROC-AUC
- [ ] Generate confusion matrix and per-class metrics
- [ ] Save best model checkpoint under `ml/models/detector/v1/`
- [ ] Write model card: architecture, training data summary, hyperparameters, performance metrics

### TODO - Task 2: Intent classifier (Phishing / Propaganda / Neutral)

- [ ] Curate intent-labeled dataset:
  - [ ] Collect phishing email examples (public phishing datasets, Nazario phishing corpus)
  - [ ] Collect propaganda text examples (news articles flagged as propaganda, social media posts)
  - [ ] Collect neutral text examples (standard news, Wikipedia excerpts, regular emails)
  - [ ] Label each sample: "PHISHING", "PROPAGANDA", or "NEUTRAL"
- [ ] Design multi-label classification architecture:
  - [ ] Option A: Separate classification head sharing the same RoBERTa backbone
  - [ ] Option B: Multi-task learning (detection + intent trained jointly)
- [ ] Train the intent classifier:
  - [ ] Use the same backbone from Task 1 (fine-tuned RoBERTa) as feature extractor
  - [ ] Add a 3-class softmax classification head
  - [ ] Train with class-weighted loss (handle potential class imbalance)
- [ ] Evaluate intent classifier: per-class precision/recall/F1, macro-F1
- [ ] Test on adversarial examples: phishing text disguised as neutral, subtle propaganda
- [ ] Save intent model checkpoint under `ml/models/intent/v1/`
- [ ] Ensure the detection and intent models can run in a single forward pass (efficiency)

---

## Phase 2 - RAG Fact-Verification & Counter-Narratives `Jul 13 - Aug 9` _(4 weeks)_

| # | Task | Details |
|:--|:-----|:--------|
| 1 | Counter-narrative generator (LLaMA 3 / local LLM) | Evidence-based rebuttals using RAG context; prompt engineering for factual, cited responses |

## Phase 2 — Real-Time Evidence Verification & Counter-Narratives
**Jul 13 – Aug 9 (4 weeks)**

| # | Task | Details |
|---|---|---|
| 1 | Real-time evidence retrieval | Search current web/news sources for evidence related to flagged claims |
| 2 | Evidence collection & ranking | Collect relevant sources, extract useful evidence, and capture source URL, title, publication date, and retrieval time |
| 3 | Bedrock LLM integration | Use Amazon Bedrock with a suitable foundation model for evidence-grounded analysis and response generation |
| 4 | Evidence verification | Compare the flagged claim against retrieved evidence and determine whether it is supported, contradicted, partially supported, currently unverifiable, or has conflicting evidence |
| 5 | Counter-narrative generator | Generate a factual, evidence-grounded response using the retrieved evidence |
| 6 | Citation system | Ensure every factual claim and citation points to an actual retrieved source |
| 7 | Conflicting/insufficient evidence handling | Detect conflicting sources and avoid forcing an unsupported verdict when evidence is insufficient or contradictory |
| 8 | Evaluation | Evaluate factual accuracy, evidence relevance, citation correctness, freshness, and hallucination rate |
| 9 | Guardrails | Prevent fabricated sources, unsupported claims, misleading conclusions, and off-topic responses |

### TODO - Task 1: Real-Time Evidence Verification & Counter-Narrative

#### 1. Real-Time Evidence Retrieval

- [ ] Select and configure a real-time web/news search or grounding provider
- [ ] Accept flagged claims from the AEGIS detection pipeline
- [ ] Generate appropriate search queries from flagged claims
- [ ] Retrieve current and relevant sources
- [ ] Prioritize authoritative and recent sources
- [ ] Capture source metadata:
  - Source name
  - Title
  - URL
  - Publication date
  - Retrieval timestamp
  - Relevant content/snippet

#### 2. Evidence Processing

- [ ] Remove irrelevant search results
- [ ] Extract evidence relevant to the specific claim
- [ ] Preserve the relationship between evidence and its original source
- [ ] Rank evidence based on:
  - Relevance
  - Source authority
  - Recency
  - Agreement/disagreement with the claim
- [ ] Prevent older information from being treated as equivalent to current information for rapidly changing subjects

#### 3. Amazon Bedrock Integration

- [ ] Configure Amazon Bedrock for AEGIS
- [ ] Select a suitable foundation model
- [ ] Implement inference through the Bedrock API
- [ ] Send the flagged claim together with retrieved evidence
- [ ] Ensure retrieved evidence is used as the grounding context rather than relying solely on pretrained knowledge

#### 4. Evidence Verification

The system should classify claims into:

```text
SUPPORTED
CONTRADICTED
PARTIALLY_SUPPORTED
UNVERIFIABLE
CONFLICTING_EVIDENCE
```
 Do not force a definitive conclusion when retrieved evidence is insufficient
 Clearly distinguish verified evidence from uncertainty
5. Counter-Narrative Generation

Implement:

ml/counter_narrative/generator.py

Input:

flagged_text
retrieved_evidence

Output:

{
  "verdict": "CONTRADICTED",
  "counter_narrative": "...",
  "citations": [],
  "evidence_strength": 0.91
}
 Directly address the flagged claim
 Use retrieved evidence as the factual basis
 Avoid unsupported factual assertions
 Clearly communicate uncertainty when evidence is insufficient
 Prevent fabricated sources and citations
6. Citation Validation
 Verify that every generated citation corresponds to an actual retrieved source
 Verify that the cited URL exists in the retrieved evidence
 Verify that the cited evidence supports the associated statement
 Preserve source metadata with the final response

Validation flow:

Generated Citation
        ↓
Retrieved Source Exists?
        ↓
URL Matches?
        ↓
Evidence Supports Statement?
        ↓
Valid Citation
7. Current Information & Source Freshness

For rapidly changing subjects such as:

Breaking news
Current events
Technology releases
Software versions
Company announcements
Current policies

prioritize recent evidence.

Store:

{
  "published_at": "...",
  "retrieved_at": "...",
  "source": "...",
  "url": "..."
}
 Use publication date when available
 Record retrieval timestamp
 Distinguish current information from historical information
 Avoid presenting outdated information as current
8. Conflicting Evidence

When sources disagree:

Source A → Claim is supported
Source B → Claim is contradicted
 Detect conflicting evidence
 Do not force a definitive conclusion
 Return CONFLICTING_EVIDENCE
 Present the relevant disagreement with citations
9. Evaluation

Create a test set of 100+ claims covering:

Current news
Technology
Public claims
Phishing-related claims
Propaganda-related claims

Evaluate:

 Factual accuracy
 Evidence relevance
 Source freshness
 Citation correctness
 Hallucination rate
 Verdict correctness
 Counter-narrative quality
10. Guardrails

Implement safeguards against:

 Fabricated sources
 Fabricated URLs
 Unsupported factual claims
 Outdated evidence being presented as current
 Overconfident conclusions
 Conflicting evidence being hidden
 Off-topic responses

### Phase 2 Architecture

```text
                    AEGIS INPUT
                         |
                         v
                 AI/Human Detector
                         |
                         v
                  Intent Classifier
                         |
                  +------+------+
                  |             |
               Neutral        Flagged
                                |
                                v
                         Claim Extraction
                                |
                                v
                       Real-Time Search
                                |
                    +-----------+-----------+
                    |                       |
                    v                       v
              Recent News           Official Sources
                    |                       |
                    +-----------+-----------+
                                |
                                v
                         Evidence Ranking
                                |
                                v
                         Amazon Bedrock
                                |
                                v
                     Evidence Verification
                                |
              +-----------------+-----------------+
              |                 |                 |
              v                 v                 v
          Supported        Contradicted      Unverifiable
              |                 |                 |
              +-----------------+-----------------+
                                |
                                v
                     Counter-Narrative
                                |
                                v
                     Validated Citations
                                |
                                v
                         AEGIS Output
```

## Phase 3 - Agentic Monitoring System `Aug 10 - Sep 6` _(4 weeks)_

| # | Task | Details |
|:--|:-----|:--------|
| 1 | LangGraph multi-agent architecture | Co-design with Member 1: Define agent roles, state graph, and inter-agent communication |
| 2 | Forensic attribution & model fingerprinting | Co-work with Member 3: Stylometry + embedding similarity for model-family identification |

### TODO - Task 1: LangGraph multi-agent architecture

- [ ] Co-design session with Member 1: define agent responsibilities and data flow
- [ ] Define agent role specifications:
  - [ ] Observer Agent: what data it watches, what it passes downstream, filtering rules
  - [ ] Risk Agent: how it calls the detection model, how it scores risk, escalation rules
  - [ ] Forensic Agent: when it activates (only high-risk), what attribution info it produces
- [ ] Define inter-agent communication protocol:
  - [ ] Shared state schema (what fields each agent reads and writes)
  - [ ] Conditional routing rules (risk thresholds for escalation paths)
- [ ] Implement agent node functions in LangGraph:
  - [ ] Each agent as a Python function: takes state -> performs action -> returns updated state
- [ ] Test the agent graph with sample data: feed mock threat data through the full pipeline
- [ ] Document the agent architecture with a state diagram

### TODO - Task 2: Forensic attribution & model fingerprinting

- [ ] Research model fingerprinting techniques:
  - [ ] Stylometric analysis: vocabulary richness, POS tag patterns, sentence length distribution
  - [ ] Embedding-based similarity: compute text embeddings and compare against model profiles
  - [ ] Token probability analysis: use log-probability patterns unique to each model family
- [ ] Build a reference profile database:
  - [ ] Generate 1K+ samples from each target model (GPT-4, Claude, LLaMA 3, Gemini)
  - [ ] Compute average embedding vectors and stylometric feature vectors for each model
  - [ ] Store profiles in a lookup table under `ml/forensics/profiles/`
- [ ] Implement fingerprinting module (`ml/forensics/fingerprint.py`):
  - [ ] Input: unknown text
  - [ ] Process: extract features -> compare against all model profiles -> rank similarity
  - [ ] Output: `{ top_match: str, confidence: float, all_scores: dict }`
- [ ] Co-work with Member 3: combine stylometric features (Member 3) + embedding similarity (Member 2)
- [ ] Evaluate attribution accuracy on a labeled test set:
  - [ ] Accuracy per model family (can we distinguish GPT-4 from Claude?)
  - [ ] Confusion matrix across model families
  - [ ] Edge cases: paraphrased AI text, human-edited AI text, mixed authorship
- [ ] Integrate fingerprinting into the Forensic Agent (called by LangGraph when risk is high)

---

## Phase 4 - Dashboard & Integration `Sep 7 - Sep 27` _(3 weeks)_

| # | Task | Details |
|:--|:-----|:--------|
| 1 | Blockchain audit trail (prototype) | Tamper-proof log of shared intelligence events; hash-chain or Hyperledger Fabric prototype |

### TODO - Task 1: Blockchain audit trail (prototype)

- [ ] Research and select blockchain approach:
  - [ ] Option A: Simple hash-chain (SHA-256 linked blocks) - lightweight, no external dependencies
  - [ ] Option B: Hyperledger Fabric local testnet - enterprise-grade, but heavier setup
  - [ ] Recommend Option A for MVP, document Option B as future work
- [ ] Design the audit trail data structure:
  - [ ] Block: `{ index, timestamp, event_data, previous_hash, hash, nonce }`
  - [ ] Event data: `{ threat_id, action_taken, shared_with, analyst_id, classification }`
- [ ] Implement hash-chain module (`blockchain/audit_chain.py`):
  - [ ] `create_genesis_block()` - initialize the chain
  - [ ] `add_block(event_data)` - hash previous block + event data, append new block
  - [ ] `verify_chain()` - walk the chain and verify all hashes are consistent
  - [ ] `get_chain()` - return the full chain for display
- [ ] Create API endpoints for the audit trail:
  - [ ] `POST /api/v1/audit/log` - add a new intelligence sharing event
  - [ ] `GET /api/v1/audit/chain` - retrieve the full audit chain
  - [ ] `GET /api/v1/audit/verify` - run integrity check, return pass/fail
- [ ] Write a tamper detection demo:
  - [ ] Script that adds entries, then manually corrupts one block, then runs verify to show detection
- [ ] Document the blockchain architecture and design decisions

---

## Phase 5 - Testing, Documentation & Submission `Sep 28 - Oct 31` _(5 weeks)_

| # | Task | Details |
|:--|:-----|:--------|
| 1 | Model evaluation report (precision, recall, F1) | Co-work with Member 4: Benchmark AEGIS against GPTZero, OpenAI detector |
| 2 | Demo preparation & dry runs | End-to-end demo walkthrough with all team members |

### TODO - Task 1: Model evaluation report

- [ ] Prepare evaluation datasets:
  - [ ] Use the held-out test set from Phase 0 (10% split)
  - [ ] Add fresh evaluation samples: generate new AI text post-training to test generalization
  - [ ] Include adversarial samples: paraphrased AI text, watermark-stripped text, human-edited AI text
- [ ] Run AEGIS detection model on all evaluation datasets and record predictions
- [ ] Compute metrics: accuracy, precision, recall, F1-score, ROC-AUC
- [ ] Generate visualizations:
  - [ ] ROC curves for detection model
  - [ ] Precision-recall curves
  - [ ] Confusion matrices (binary detection + intent classification)
  - [ ] Per-model-family detection rates (is GPT-4 text harder to detect than LLaMA?)
- [ ] Benchmark against competitors:
  - [ ] Test the same evaluation set on GPTZero API
  - [ ] Test on OpenAI's AI text classifier (if available)
  - [ ] Create comparison table: AEGIS vs GPTZero vs OpenAI on same data
- [ ] Co-work with Member 4: write ablation study
  - [ ] Impact of stylometric features on accuracy (with vs without)
  - [ ] Impact of intent classification head on overall detection
  - [ ] Impact of dataset size (learning curves)
- [ ] Compile the full evaluation report as a section for the final project report

### TODO - Task 2: Demo preparation & dry runs

- [ ] Prepare ML-specific demo content:
  - [ ] 3-5 AI-generated text samples of varying difficulty (obvious, moderate, hard to detect)
  - [ ] 3-5 human-written text samples as control
  - [ ] 1-2 phishing email samples, 1-2 propaganda samples for intent classification demo
- [ ] Prepare a walkthrough script for the ML pipeline portion of the demo
- [ ] Run 2-3 dry runs with the full team, identify and fix issues
- [ ] Have backup: pre-computed results in case live inference fails during demo

---

## Summary of Key Responsibilities

```
Phase 0 > Dataset collection & curation (AI vs Human text)
Phase 1 > Fine-tune RoBERTa/DeBERTa, intent classifier
Phase 2 > Counter-narrative generator (LLaMA 3)
Phase 3 > LangGraph agent design, forensic attribution & fingerprinting
Phase 4 > Blockchain audit trail prototype
Phase 5 > Model evaluation report, benchmarking
```
