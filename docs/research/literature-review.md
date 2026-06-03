# Literature Review & Model Benchmarking
## AEGIS — AI-Generated Text Detection, Stylometry, Fact Verification and Propagation Analysis

**Author / Owner:** Member 4 — Akhil Pandey  
**Primary responsibilities:** Feature Engineering, GNN Visualization, Model Evaluation  
**Phase:** Phase 0 — Foundation & Research  
**Deliverable:** `docs/research/literature-review.md`

---

## 1. Executive Summary

This literature review evaluates the research foundations relevant to the AEGIS pipeline described in the project assignment. The assignment requires a review of Transformer-based candidate models (RoBERTa, DeBERTa and T5), AI-generated-text detection approaches (including DetectGPT and GLTR), stylometric/authorship-analysis methods, and graph-based misinformation detection. It also requires a benchmark plan covering model parameters, accuracy, F1, inference latency and VRAM, followed by a recommendation of the primary model and the stylometric features to implement.

The literature indicates that the strongest architecture for the project's **supervised detection core** is a pretrained bidirectional Transformer fine-tuned as a binary classifier. RoBERTa is a strong baseline because of its robust BERT pretraining recipe and mature implementation ecosystem. DeBERTa is particularly attractive because disentangled content/position representations and its improved pretraining strategy provide strong language-understanding performance. DeBERTaV3 further replaces masked-language modeling with ELECTRA-style replaced-token detection and reports stronger downstream results than the earlier DeBERTa versions.

T5 is highly capable but is less directly aligned with the project's binary classification requirement because its central design is a unified text-to-text formulation. It is more naturally positioned as a generation/verification component or a research baseline than as the first choice for the detector.

The AI-detection literature provides a complementary perspective. GLTR demonstrates that token-rank and likelihood statistics expose useful generation artifacts, while DetectGPT uses probability curvature and avoids training a separate detector. These approaches motivate the project's token-probability and perplexity features, but they also demonstrate that AI detection is distribution-dependent and should not be treated as a deterministic property of all generated text.

Stylometric research supports the use of measurable writing-style features such as vocabulary richness, word/character distributions and other statistical style markers. For AEGIS, these should be treated as complementary signals rather than replacements for a Transformer detector.

Graph-based misinformation research demonstrates that content alone is insufficient for social-media misinformation analysis. Propagation structure, user interactions and social context can provide additional predictive signal. This directly supports the later AEGIS GNN component, where content nodes and propagation edges are represented as a graph and GNN embeddings are used for coordination/community analysis.

**Initial recommendation:** use `microsoft/deberta-v3-base` as the primary supervised detector candidate, compare it fairly against RoBERTa using the project's fixed dataset split, and augment the selected Transformer with a compact, empirically validated stylometric feature set. Do not claim DeBERTa is definitively superior for AEGIS until the project-specific benchmark is executed.

---

## 2. Research Objectives

The literature review addresses five objectives:

1. Understand the Transformer architecture underlying modern NLP encoders.
2. Compare RoBERTa, DeBERTa/DeBERTaV3 and T5 as candidate architectures.
3. Identify useful signals for detecting AI-generated text.
4. Identify stylometric features suitable for the AEGIS feature-engineering pipeline.
5. Understand how graph representations can model misinformation propagation and coordinated activity.

The project assignment specifically asks for at least ten relevant papers and requires a comparison table containing model parameters, accuracy, F1, inference latency and VRAM. Where direct project testing is not yet available, published/model-card results should be treated as reference evidence rather than as AEGIS results.

---

## 3. Literature Corpus

| # | Paper / Source | Year | Area | Relevance to AEGIS |
|---|---|---:|---|---|
| 1 | Attention Is All You Need — Vaswani et al. | 2017 | Transformer architecture | Foundation |
| 2 | RoBERTa: A Robustly Optimized BERT Pretraining Approach — Liu et al. | 2019 | Encoder pretraining | Detection baseline |
| 3 | DeBERTa: Decoding-enhanced BERT with Disentangled Attention — He et al. | 2021 | Encoder architecture | Primary candidate |
| 4 | DeBERTaV3: Improving DeBERTa using ELECTRA-Style Pre-Training with Gradient-Disentangled Embedding Sharing — He et al. | 2021/2023 | Encoder pretraining | Primary candidate implementation |
| 5 | Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer — Raffel et al. | 2020 | T5 | Candidate/reference |
| 6 | GLTR: Statistical Detection and Visualization of Generated Text — Gehrmann et al. | 2019 | AI-text detection | Token probability/rank features |
| 7 | DetectGPT: Zero-Shot Machine-Generated Text Detection using Probability Curvature — Mitchell et al. | 2023 | AI-text detection | Probability-based detection |
| 8 | Fast-DetectGPT: Efficient Zero-Shot Detection of Machine-Generated Text via Conditional Probability Curvature — Bao et al. | 2023 | Efficient AI detection | Latency/efficiency insight |
| 9 | Authorship Attribution Methods, Challenges, and Future Research Directions: A Comprehensive Survey | 2024 | Stylometry | Feature-engineering foundation |
| 10 | Authorship attribution of texts: a review | 2005 | Stylometry | Classical authorship foundation |
| 11 | Fake News Detection on Social Media: A Data Mining Perspective — Shu et al. | 2017 | Misinformation | Social context |
| 12 | FANG: Leveraging Social Context for Fake News Detection Using Graph Representation — Nguyen et al. | 2020 | Graph misinformation detection | GNN design |
| 13 | GCAN: Graph-aware Co-Attention Networks for Explainable Fake News Detection on Social Media — Lu & Li | 2020 | Graph misinformation detection | Explainable propagation analysis |
| 14 | Fake News Detection Through Graph-based Neural Networks: A Survey | 2023 | GNN survey | GNN architecture selection |

---

# 4. Transformer Architecture Foundation

## 4.1 Attention Is All You Need

**Vaswani et al., 2017**

The Transformer introduced an encoder-decoder architecture based entirely on attention rather than recurrence or convolution. The key architectural idea is self-attention: each token can directly interact with other tokens in the sequence, allowing the model to construct contextual representations while enabling substantial parallelization during training.

The original paper demonstrated strong machine-translation performance while reducing the sequential constraints associated with recurrent architectures.

### Key concepts

- Self-attention
- Query, Key and Value representations
- Multi-head attention
- Positional encoding
- Position-wise feed-forward networks
- Residual connections and layer normalization
- Parallel sequence processing

### Relevance to AEGIS

RoBERTa and DeBERTa are Transformer encoder models. Understanding self-attention is therefore necessary for explaining why contextual embeddings are effective for distinguishing human and machine-written text.

The Transformer does not itself solve AI-text detection. It provides the representation-learning foundation on which the supervised detector can be built.

### Project implication

The AEGIS detector should treat the Transformer as a learned representation extractor:

```text
Raw text
   ↓
Tokenizer
   ↓
Transformer encoder
   ↓
Contextual representation
   ↓
Classification head
   ↓
P(AI), P(Human)
```

---

# 5. Candidate Transformer Models

## 5.1 RoBERTa

**Liu et al., 2019**

RoBERTa is a robustly optimized version of BERT. The authors showed that BERT's original training setup was not fully optimized and that changes to training data, batch size, training duration, masking strategy and other hyperparameters substantially affect downstream performance.

RoBERTa uses masked language modeling and is designed primarily as a bidirectional encoder for downstream language-understanding tasks.

### Important findings

RoBERTa's reported evaluation demonstrated strong performance across GLUE, RACE and SQuAD. The Hugging Face `roberta-base` model card reports a model size of roughly 0.1B parameters and provides downstream GLUE scores for the base model.

### Strengths

- Strong and well-understood encoder architecture.
- Mature ecosystem.
- Excellent baseline for sequence classification.
- Large amount of implementation and fine-tuning support.
- Computationally more manageable than large generative models.

### Limitations

- Its performance depends strongly on fine-tuning data and distribution.
- A classifier trained on one set of generators/domains may not generalize to unseen generators.
- A high benchmark score on generic NLP tasks does not imply high AI-text-detection performance.

### AEGIS role

RoBERTa should be the **baseline detector** against which DeBERTa is compared.

---

## 5.2 DeBERTa

**He et al., 2020/2021**

DeBERTa introduces two major architectural changes over BERT/RoBERTa:

1. **Disentangled attention:** content and position are represented separately and their interactions are modeled using separate attention components.
2. **Enhanced mask decoder:** absolute positional information is incorporated at the decoding stage for masked-token prediction.

The original paper also investigates virtual adversarial training to improve fine-tuning generalization.

### Reported evidence

The original DeBERTa paper reports improvements over RoBERTa-Large on several benchmarks, including MNLI, SQuAD 2.0 and RACE.

### Strengths

- Strong contextual representation.
- Explicit treatment of content and relative position.
- Strong NLU benchmark performance.
- Good fit for classification tasks.

### Limitations

- More architectural complexity than RoBERTa.
- Larger vocabulary/model variants can create substantial memory requirements.
- Generic NLU benchmark performance must not be assumed to transfer directly to AI-text detection.

### AEGIS role

DeBERTa is the most strategically relevant candidate for the project's detector because the assignment specifically allocates the DeBERTa experiment to Member 4.

---

## 5.3 DeBERTaV3

**He, Gao & Chen, 2021**

DeBERTaV3 further improves DeBERTa by replacing traditional masked language modeling with **replaced token detection (RTD)** inspired by ELECTRA. The paper also proposes gradient-disentangled embedding sharing to avoid the conflicting optimization behavior between generator and discriminator embeddings.

The authors report strong downstream performance. The official `microsoft/deberta-v3-base` model card reports a 12-layer, 768-hidden-size architecture with 86M backbone parameters and a 128K-token vocabulary; the large vocabulary contributes substantially to total parameter count.

### Important distinction

The assignment specifies:

```text
microsoft/deberta-v3-base
```

Therefore, the Phase 1 implementation should use that exact checkpoint rather than substituting a different DeBERTa variant.

### AEGIS role

**Primary candidate for supervised AI-text classification.**

---

## 5.4 T5

**Raffel et al., 2020**

T5 proposes a unified text-to-text framework in which different NLP problems are represented as text input and text output. This simplifies the treatment of classification, question answering, summarization and other tasks under one framework.

T5's pretraining study systematically evaluates architecture, objective, dataset and transfer-learning choices. The T5-Base checkpoint has approximately 220M parameters.

### Strengths

- Unified framework.
- Strong transfer-learning performance.
- Flexible for generation and structured text transformation.
- Relevant to prompting/perturbation methods such as DetectGPT.

### Limitations for AEGIS detection

- Encoder-decoder generation is not as direct a fit for binary classification as an encoder-only classifier.
- Higher computational overhead than a compact encoder classifier for the same classification objective.
- The project already has a dedicated supervised-classification requirement, making DeBERTa/RoBERTa more operationally appropriate.

### AEGIS role

T5 should be treated primarily as a research/reference model and as a component relevant to perturbation-based detection, not necessarily as the final detector.

---

# 6. AI-Generated Text Detection Literature

## 6.1 GLTR

**Gehrmann, Strobelt & Rush, ACL 2019**

GLTR investigates statistical artifacts produced by language-model generation. Instead of requiring a sophisticated neural classifier, it exposes token-level statistics to help humans identify generated text.

The system analyzes the probability/rank of each token according to a language model and visualizes patterns that may distinguish generated text from human text.

### Key insight

Generated text can exhibit different token-selection statistics from naturally authored text. Therefore, useful features include:

- Token probability
- Token rank
- Fraction of tokens in high-probability bins
- Distribution of token likelihoods

The human-subject experiment reported an improvement in fake-text detection from 54% to 72% when participants used the GLTR annotation scheme without prior training.

### AEGIS implication

GLTR strongly motivates the project's **token probability statistics**:

```text
mean token probability
std token probability
minimum probability
maximum probability
```

These should be calculated as additional features rather than treated as a standalone detector.

---

## 6.2 DetectGPT

**Mitchell et al., ICML 2023**

DetectGPT identifies a different signal: machine-generated text tends to occupy regions of negative curvature in the log-probability function of the generating model.

The method:

1. Computes the log probability of the original passage.
2. Generates perturbed versions of the passage.
3. Computes their log probabilities.
4. Measures the probability curvature.
5. Uses the resulting statistic as a detection signal.

A major advantage is that DetectGPT does not require training a separate classifier or collecting a labeled training dataset for the detector itself.

The paper reports an improvement from 0.81 AUROC for the strongest zero-shot baseline to 0.95 AUROC on its GPT-NeoX fake-news experiment.

### Strengths

- Zero-shot.
- Does not require a detector-specific training set.
- Theoretical connection to the generating model's probability landscape.

### Limitations

- Computationally expensive because perturbations require repeated model scoring.
- The method is model-dependent.
- It is not equivalent to a robust universal detector.
- Its strongest setting assumes access to useful language-model probabilities.

### AEGIS implication

DetectGPT provides theoretical support for probability-based features, but the project's real-time scoring requirements make direct perturbation-heavy detection less attractive as the primary production detector.

---

## 6.3 Fast-DetectGPT

**Bao et al., 2023**

Fast-DetectGPT addresses the computational cost of DetectGPT by replacing the perturbation procedure with a more efficient sampling-based approach using conditional probability curvature.

The authors report large efficiency improvements and substantially faster detection compared with DetectGPT.

### AEGIS implication

This work reinforces an important engineering principle:

> A detection method must be evaluated not only on discrimination quality but also on inference cost.

This is directly relevant to the Phase 0 benchmark requirement and the later Phase 3 target of low-latency scoring.

---

## 6.4 GPTZero Methodology

The project assignment explicitly mentions GPTZero methodology as an AI-text-detection reference.

For this literature review, GPTZero should be treated as a **commercial detector/reference system**, not as a peer-reviewed architectural foundation unless the team has a specific primary technical publication to cite.

Its relevance is primarily comparative:

- It demonstrates the practical demand for AI-text detection.
- It provides a candidate external baseline for the final evaluation.
- Its output can be compared against AEGIS on a controlled test set.

The final project should avoid presenting undocumented proprietary implementation details as established scientific facts.

---

# 7. Stylometric Analysis

## 7.1 Authorship Attribution

Stylometry studies measurable properties of writing style to distinguish authors or verify authorship. Classical and modern literature considers lexical, syntactic, character-level and statistical features.

A recent comprehensive survey categorizes authorship-attribution methods into stylistic, statistical, language, machine-learning and deep-learning approaches and surveys the feature sets used by these systems.

### Important principle

Stylometry captures **how something is written**, whereas Transformer semantic representations capture **what the text means in context**.

For AEGIS, these are complementary signals.

---

# 8. Recommended Stylometric Feature Set

The project specification already defines the target features. They can be grouped into five categories.

## 8.1 Entropy

### Character-level entropy

Measures the uncertainty/diversity of characters:

```text
H(X) = -Σ p(x) log2 p(x)
```

where `p(x)` is the frequency of character `x`.

### Word-level entropy

Measures the distribution of words.

### Bigram entropy

Measures the diversity of adjacent word pairs.

### Why useful?

Generated text may exhibit different distributional regularities from human text. However, entropy is strongly affected by:

- text length,
- domain,
- vocabulary,
- punctuation,
- preprocessing.

Therefore entropy should be evaluated empirically rather than assumed to always be higher/lower for AI text.

---

## 8.2 Perplexity

Perplexity measures how surprised a reference language model is by a sequence.

For average negative log-likelihood:

```text
PPL = exp(
    average negative log-likelihood
)
```

The project specifies GPT-2 as the reference model.

### Important implementation point

Perplexity is **model-dependent**.

Therefore:

```text
GPT-2 perplexity
```

should be treated as a feature generated by a fixed reference model, not as an absolute measure of "human-ness".

---

## 8.3 Burstiness

The assignment proposes:

```text
Burstiness = (std - mean) / (std + mean)
```

using inter-arrival/frequency-related statistics.

Burstiness is intended to capture whether events such as repeated word usage occur in clusters rather than at a uniform rate.

### Potential issue

The exact definition must remain fixed across the dataset. Different burstiness formulations exist, so the implementation should document the chosen definition precisely.

---

## 8.4 Vocabulary Richness

The project specifies:

### Type-Token Ratio

```text
TTR = unique words / total words
```

### Hapax Legomena Ratio

Measures the proportion of words occurring exactly once.

### Yule's K

Measures lexical concentration/repetition.

### Caveat

TTR is highly dependent on document length. Therefore, comparisons across substantially different text lengths should either:

- normalize document lengths,
- use a length-aware variant,
- or explicitly include text length as an analysis variable.

---

## 8.5 Token Probability Statistics

For each token, obtain a probability from the reference language model.

Calculate:

```text
mean
standard deviation
minimum
maximum
```

Potential extensions:

```text
median
percentiles
fraction of tokens above probability thresholds
probability/rank histogram
```

However, additional features should only be retained if they improve validation performance.

---

# 9. Stylometric Feature Pipeline

The Phase 1 specification proposes:

```python
features = extract_stylometric_features(text)
```

The expected output is conceptually:

```python
{
    "char_entropy": float,
    "word_entropy": float,
    "bigram_entropy": float,
    "perplexity": float,
    "burstiness": float,
    "ttr": float,
    "hapax_ratio": float,
    "yules_k": float,
    "avg_token_prob": float,
    "std_token_prob": float,
    "min_token_prob": float,
    "max_token_prob": float
}
```

### Recommended implementation architecture

```text
                    ┌── Character statistics
                    │
                    ├── Word statistics
Raw text ────────────┼── Bigram statistics
                    │
                    ├── GPT-2 probability
                    │
                    └── Vocabulary statistics
                             │
                             ↓
                    Feature normalization
                             │
                             ↓
                    Feature vector
```

---

# 10. Feature Selection Methodology

Do not select features merely because they appear in papers.

The project should empirically determine which features are useful.

Recommended process:

```text
AI/Human dataset
      ↓
Extract all features
      ↓
Check missing/invalid values
      ↓
Standardize numerical features
      ↓
Compare class distributions
      ↓
Mutual Information
      ↓
Chi-Squared where applicable
      ↓
Correlation analysis
      ↓
Feature importance
      ↓
Ablation study
```

### Key analyses

For each feature calculate:

- Mean
- Standard deviation
- Median
- Interquartile range
- AI vs Human distribution
- Effect size where appropriate
- Mutual information with label

The project should avoid concluding that a feature is useful based only on correlation. A feature may correlate with the label because of dataset artifacts rather than genuine authorship characteristics.

---

# 11. Graph-Based Misinformation Detection

## 11.1 Fake News Detection on Social Media: A Data Mining Perspective

**Shu et al., 2017**

This survey emphasizes that social-media misinformation cannot always be detected reliably from article text alone. Social engagement and user behavior provide additional information.

Important contextual signals include:

- user interactions,
- propagation patterns,
- social engagement,
- source characteristics.

### AEGIS implication

This supports the project's decision to include a graph-based propagation layer rather than relying entirely on textual classification.

---

## 11.2 FANG

**Nguyen et al., CIKM 2020**

FANG introduces a graphical representation of social context for fake-news detection. The approach focuses on representation learning from social information and is designed to scale more effectively than approaches requiring the entire graph to be maintained during inference.

The paper reports improvements over graphical and non-graphical baselines and robustness with limited training data.

### AEGIS implication

The later GNN architecture should represent not just text, but relationships among:

```text
content
users
interactions
propagation
```

This aligns strongly with the project's proposed graph model.

---

## 11.3 GCAN

**Lu & Li, ACL 2020**

GCAN models a source tweet together with the sequence of retweet users. It combines graph-aware modeling with co-attention and aims to provide explanations by identifying suspicious users and relevant words.

The paper reports an average 16% accuracy improvement over state-of-the-art methods in its experiments.

### AEGIS implication

The project can borrow two important concepts:

1. Propagation/user structure provides useful information.
2. Graph models can support explainability rather than only classification.

This is particularly relevant to the requested GNN visualization.

---

## 11.4 GNN Survey

Recent surveys of GNN-based fake-news detection classify methods according to how graphs represent information, including:

- propagation-based graphs,
- social-context graphs,
- knowledge-driven graphs,
- heterogeneous graphs.

The literature also identifies challenges involving graph construction, evolving social networks, incomplete information, generalization and interpretability.

### AEGIS implication

The project's graph should not be treated as a generic adjacency matrix. The graph schema must encode meaningful relationships.

The project specification already proposes:

```text
Nodes:
    content
    timestamp
    platform
    author_id
    risk_score

Edges:
    REPOST
    REPLY
    QUOTE
    SIMILAR_CONTENT
```

This is a reasonable heterogeneous propagation representation.

---

# 12. Cross-Paper Synthesis

The literature can be organized into three complementary signal families.

## 12.1 Semantic signal

Provided primarily by:

```text
RoBERTa / DeBERTa
```

Captures contextual patterns in text.

## 12.2 Statistical/stylometric signal

Provided by:

```text
Entropy
Perplexity
Burstiness
Vocabulary richness
Token probabilities
```

Captures measurable writing and generation characteristics.

## 12.3 Social/propagation signal

Provided by:

```text
GNN
Propagation graph
User interactions
Content relationships
```

Captures how information spreads.

### Overall architecture

```text
                 ┌─────────────────────┐
                 │      Raw Text       │
                 └──────────┬──────────┘
                            │
             ┌──────────────┴──────────────┐
             ↓                             ↓
     Transformer Detector          Stylometric Engine
     RoBERTa / DeBERTa             entropy / PPL / etc.
             │                             │
             └──────────────┬──────────────┘
                            ↓
                    Detection Score
                            │
                            ↓
                    Risk Scoring Layer
                            │
                            ↓
                 ┌──────────────────────┐
                 │ Propagation / GNN    │
                 └──────────────────────┘
                            │
                            ↓
                  Coordinated activity /
                  narrative analysis
```

This architecture is consistent with the responsibilities assigned to Member 4 across Phases 0–5.

---

# 13. Benchmark Strategy

## 13.1 Required Benchmark Dimensions

The assignment specifies:

| Metric | Purpose |
|---|---|
| Parameters | Model capacity/resource requirement |
| Accuracy | Overall classification correctness |
| F1 | Balance between precision and recall |
| Inference latency | Production responsiveness |
| VRAM | Hardware requirement |

The critical point is that published benchmark numbers cannot be directly substituted for AEGIS measurements.

---

## 13.2 Literature Benchmark Reference

| Model | Approx. Model Size / Parameters | Published Evidence | AI-Text Detection Result | Latency | VRAM |
|---|---:|---|---|---|---|
| RoBERTa-base | ~0.1B | Strong GLUE results; HF model card reports 0.1B params | **Not established from generic NLP benchmark** | Measure locally | Measure locally |
| DeBERTa-v3-base | ~183M total; 86M backbone + large embedding layer | Strong SQuAD/MNLI results | **Not established from generic NLP benchmark** | Measure locally | Measure locally |
| T5-base | 220M | Strong results across many text-to-text tasks | **Not established** | Measure locally | Measure locally |
| DetectGPT | Depends on reference/generator LM | 0.95 AUROC vs 0.81 baseline on reported GPT-NeoX fake-news experiment | 0.95 AUROC in cited setting | Higher computational cost | Measure locally |
| GLTR | Reference LM dependent | Human detection improved 54% → 72% with visualization | Human-assisted, not directly comparable | Interactive | Measure locally |

**Important:** These values are not an AEGIS benchmark. They are literature/model-card reference points. The final project comparison must use the same dataset, split, hardware and evaluation protocol for all candidate models.

---

# 14. Proposed AEGIS Model Benchmark

## Dataset Protocol

Before executing the benchmark, record:

```text
Dataset name:
Number of samples:
AI samples:
Human samples:
Domains:
Generator models represented:
Train split:
Validation split:
Test split:
Maximum sequence length:
Preprocessing:
Hardware:
GPU:
CUDA:
PyTorch:
Transformers version:
```

## Experiment Matrix

### RoBERTa

```text
Model:
    roberta-base

Task:
    binary classification

Labels:
    HUMAN / AI
```

### DeBERTa

```text
Model:
    microsoft/deberta-v3-base

Learning rates:
    1e-5
    2e-5
    5e-5

Batch sizes:
    16
    32

Epochs:
    3
    5
```

The Phase 1 assignment explicitly specifies this hyperparameter grid for the DeBERTa experiment.

### Evaluation

For every model report:

```text
Accuracy
Precision
Recall
F1
Confusion matrix
Inference latency
Peak VRAM
Training time
```

Latency should additionally be measured as:

```text
p50
p95
p99
```

where feasible.

---

# 15. Recommended Experimental Controls

To ensure a fair comparison:

1. Use the same dataset.
2. Use the same train/validation/test split.
3. Use the same preprocessing.
4. Use the same maximum sequence length.
5. Use the same evaluation metrics.
6. Use the same hardware.
7. Run inference using the same batch sizes when measuring throughput.
8. Record random seeds.
9. Save model configuration and software versions.
10. Repeat the best configuration if stochastic variance is significant.

---

# 16. Feature Integration Strategy

The assignment proposes two approaches.

## Option A — Feature fusion

```text
DeBERTa representation
        +
Stylometric vector
        ↓
Concatenation
        ↓
Classification head
        ↓
AI/Human probability
```

Example:

```text
[CLS representation] = 768 dimensions
Stylometric vector = N dimensions

combined =
    [CLS representation || stylometric features]
```

Advantages:

- Direct joint learning.
- The classifier can learn interactions between semantic and stylistic features.

Risks:

- Feature-scale mismatch.
- Stylometric leakage.
- Increased complexity.

---

## Option B — Ensemble

```text
                ┌── DeBERTa → P(AI)
Input text ─────┤
                └── Stylometry → P(AI)

                    ↓
              Ensemble score
```

Advantages:

- Easier to debug.
- Independent ablation.
- Easier feature interpretability.

For the first implementation, **Option B is recommended as the experimental baseline**, followed by Option A if the team wants to investigate joint feature fusion.

---

# 17. Ablation Strategy

The final system should demonstrate whether every component actually contributes.

### Experiment 1

```text
Transformer only
vs
Transformer + stylometric features
```

### Experiment 2

```text
Stylometric only
vs
Transformer only
vs
Transformer + stylometric
```

### Experiment 3

```text
DeBERTa
vs
RoBERTa
```

### Experiment 4

```text
Known generators in training
vs
Unseen generator in testing
```

### Experiment 5

```text
News domain
vs
Social-media domain
```

These experiments are more informative than reporting one aggregate accuracy number.

---

# 18. Risk Analysis

## 18.1 Distribution Shift

A detector trained on text from one generation model may fail on text from a newer or unseen model.

**Mitigation:**

- Multi-generator training.
- Cross-generator evaluation.
- Periodic retraining.
- Confidence-aware outputs.

---

## 18.2 Paraphrasing

AI text can be paraphrased, potentially destroying detector-specific artifacts.

**Mitigation:**

- Include paraphrased AI samples in evaluation.
- Test robustness against rewriting.
- Use multiple signal types rather than a single detector score.

---

## 18.3 Short Text

Entropy, vocabulary richness and perplexity are unstable for very short documents.

**Mitigation:**

- Minimum-length threshold.
- Aggregate multiple messages where appropriate.
- Return lower confidence when insufficient text is available.

---

## 18.4 Domain Shift

News, academic writing, social media and informal conversation have substantially different stylistic distributions.

**Mitigation:**

- Stratified evaluation by domain.
- Domain-balanced training data.
- Cross-domain testing.

---

## 18.5 False Positives

Human text that is highly structured or formulaic may resemble generated text.

**Mitigation:**

- Optimize for precision and recall rather than accuracy alone.
- Provide confidence rather than a binary accusation.
- Preserve an "uncertain/review" path.

---

## 18.6 Detector Arms Race

As generation models evolve, static detectors may become obsolete.

**Mitigation:**

- Treat detection as probabilistic.
- Monitor performance over time.
- Maintain modular features.
- Include external baseline comparisons.

---

## 18.7 Stylometric Bias

Features can unintentionally learn domain, author or demographic artifacts rather than AI generation.

**Mitigation:**

- Evaluate across authors and domains.
- Perform leakage analysis.
- Use balanced datasets.
- Avoid interpreting a feature as causal evidence of AI generation.

---

# 19. Final Recommendation

## Primary Model

**Recommended starting point: `microsoft/deberta-v3-base`.**

Rationale:

1. It is explicitly assigned to Member 4 in Phase 1.
2. It is an encoder architecture suited to sequence classification.
3. DeBERTa's disentangled attention provides a stronger contextual representation design than the original BERT family.
4. DeBERTaV3's ELECTRA-style replaced-token detection improves pretraining efficiency/performance.
5. The official model card reports strong NLU performance relative to the listed baselines.
6. It provides a practical balance between representation quality and a manageable base-model scale compared with very large generative models.

**However:** this is a research hypothesis, not the final empirical conclusion. RoBERTa must be benchmarked using exactly the same AEGIS dataset and evaluation protocol.

---

# 20. Recommended Stylometric Features

Implement the following first:

### Tier 1 — Core

```text
1. Character entropy
2. Word entropy
3. Bigram entropy
4. GPT-2 perplexity
5. Burstiness
6. TTR
7. Hapax ratio
8. Yule's K
9. Mean token probability
10. Token probability standard deviation
```

### Tier 2 — Optional

```text
11. Minimum token probability
12. Maximum token probability
13. Probability percentiles
14. Token-rank statistics
```

Tier 2 should only be retained if ablation/feature-importance experiments show measurable benefit.

---

# 21. Recommended AEGIS Detection Stack

```text
                         ┌──────────────────┐
                         │    Input Text    │
                         └────────┬─────────┘
                                  │
                    ┌─────────────┴─────────────┐
                    │                           │
                    ↓                           ↓
             DeBERTa-v3-base              Stylometry
                    │                           │
                    │                  ┌────────┴────────┐
                    │                  │                 │
                    │               Entropy          Perplexity
                    │               Burstiness       Vocabulary
                    │               Token Prob.      Statistics
                    │                  │                 │
                    └──────────────────┴─────────────────┘
                                       │
                                       ↓
                              Detection Layer
                                       │
                                       ↓
                              P(AI) / P(Human)
                                       │
                                       ↓
                               Risk Scoring
                                       │
                         ┌─────────────┴─────────────┐
                         ↓                           ↓
                  Text-level risk             Propagation graph
                                                     │
                                                     ↓
                                               GNN analysis
```

---

# 22. Connection to Later Project Phases

The literature review should directly inform implementation rather than remain a standalone academic exercise.

| Phase | Literature-derived decision |
|---|---|
| Phase 0 | Select DeBERTa/RoBERTa candidates and stylometric features |
| Phase 1 | Fine-tune DeBERTa and implement stylometry |
| Phase 1 | Compare Transformer-only vs Transformer + stylometry |
| Phase 2 | Use retrieval/reranking for evidence-backed fact verification |
| Phase 3 | Convert detection and stylometric signals into composite risk |
| Phase 4 | Model propagation using GNN |
| Phase 5 | Evaluate robustness, generalization and ablations |

---

# 23. Research Gaps Identified

The literature suggests several gaps that AEGIS should explicitly investigate.

### Gap 1 — Cross-generator generalization

A detector can perform well on known generators but fail on unseen generators.

**AEGIS experiment:** train on GPT-4 + human and test on Claude + human, as specified in the project plan.

### Gap 2 — Cross-domain generalization

A detector trained on news may exploit domain-specific writing patterns.

**AEGIS experiment:** train on news and evaluate on social media.

### Gap 3 — Combining semantic and stylometric signals

Transformer representations and statistical features capture different properties.

**AEGIS experiment:** Transformer-only vs Transformer + stylometry.

### Gap 4 — Detection plus propagation context

Text-level classification does not explain how misinformation spreads.

**AEGIS experiment:** connect risk-scored content to a propagation graph and use GNN embeddings for coordinated-activity analysis.

### Gap 5 — Operational efficiency

High detection accuracy is insufficient if the detector cannot meet production latency.

**AEGIS experiment:** measure p50/p95/p99 latency, throughput and VRAM.

---

# 24. Conclusion

The reviewed literature supports a layered architecture rather than a single detection technique.

Transformer encoders provide the strongest foundation for supervised semantic classification. RoBERTa is an essential baseline because of its mature and well-studied architecture. DeBERTa/DeBERTaV3 is the preferred candidate for the AEGIS detection core because of its strong contextual representation and the project's explicit requirement to evaluate `microsoft/deberta-v3-base`.

GLTR and DetectGPT demonstrate that machine-generated text can also expose probability-based statistical signals. These findings justify the project's use of perplexity and token-probability statistics. Stylometric literature further motivates entropy, vocabulary richness and related writing-style features, but these features should be validated empirically and should not be interpreted as universal indicators of machine authorship.

For misinformation analysis, social context and propagation structure provide information unavailable from text alone. FANG, GCAN and GNN surveys support the project's later use of graph-based modeling for propagation and coordinated-activity analysis.

The resulting research direction is therefore:

```text
DeBERTa/RoBERTa
        +
Stylometric features
        +
Probability-based features
        +
Risk scoring
        +
Evidence retrieval
        +
Propagation GNN
```

The immediate next step is **not to claim final model superiority**, but to execute the controlled benchmark on the project's actual Phase 0 dataset and use the measured accuracy, F1, latency and VRAM results to make the final model-selection decision.

---

# 25. References

1. Vaswani, A., Shazeer, N., Parmar, N., et al. (2017). *Attention Is All You Need*. NeurIPS. https://arxiv.org/abs/1706.03762

2. Liu, Y., Ott, M., Goyal, N., et al. (2019). *RoBERTa: A Robustly Optimized BERT Pretraining Approach*. https://arxiv.org/abs/1907.11692

3. He, P., Liu, X., Gao, J., & Chen, W. (2021). *DeBERTa: Decoding-enhanced BERT with Disentangled Attention*. ICLR. https://arxiv.org/abs/2006.03654

4. He, P., Gao, J., & Chen, W. (2021). *DeBERTaV3: Improving DeBERTa using ELECTRA-Style Pre-Training with Gradient-Disentangled Embedding Sharing*. https://arxiv.org/abs/2111.09543

5. Raffel, C., Shazeer, N., Roberts, A., et al. (2020). *Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer*. JMLR, 21(140). https://arxiv.org/abs/1910.10683

6. Gehrmann, S., Strobelt, H., & Rush, A. (2019). *GLTR: Statistical Detection and Visualization of Generated Text*. ACL System Demonstrations. https://aclanthology.org/P19-3019/

7. Mitchell, E., Lee, Y., Khazatsky, A., Manning, C. D., & Finn, C. (2023). *DetectGPT: Zero-Shot Machine-Generated Text Detection using Probability Curvature*. ICML. https://proceedings.mlr.press/v202/mitchell23a.html

8. Bao, G., Zhao, Y., Teng, Z., Yang, L., & Zhang, Y. (2023). *Fast-DetectGPT: Efficient Zero-Shot Detection of Machine-Generated Text via Conditional Probability Curvature*. https://arxiv.org/abs/2310.05130

9. *Authorship Attribution Methods, Challenges, and Future Research Directions: A Comprehensive Survey* (2024). Information, 15(3), 131. https://www.mdpi.com/2078-2489/15/3/131

10. *Authorship attribution of texts: a review* (2005). Electronic Notes in Discrete Mathematics, 21, 353–357. https://doi.org/10.1016/j.endm.2005.07.064

11. Shu, K., Sliva, A., Wang, S., Tang, J., & Liu, H. (2017). *Fake News Detection on Social Media: A Data Mining Perspective*. ACM SIGKDD Explorations Newsletter, 19(1), 22–36. https://doi.org/10.1145/3137597.3137600

12. Nguyen, V.-H., Sugiyama, K., Nakov, P., & Kan, M.-Y. (2020). *FANG: Leveraging Social Context for Fake News Detection Using Graph Representation*. CIKM, 1165–1174. https://doi.org/10.1145/3340531.3412046

13. Lu, Y.-J., & Li, C.-T. (2020). *GCAN: Graph-aware Co-Attention Networks for Explainable Fake News Detection on Social Media*. ACL, 505–514. https://aclanthology.org/2020.acl-main.48/

14. Gong, S., Sinnott, R. O., Qi, J., & Paris, C. (2023). *Fake News Detection Through Graph-based Neural Networks: A Survey*. https://arxiv.org/abs/2307.12639

---

## Source-control note

This document separates:
- **Published literature findings** from
- **Project-specific recommendations** and
- **Future measurements that must be obtained experimentally**.

No AEGIS accuracy, F1, latency or VRAM result should be reported until the controlled benchmark has actually been executed.
