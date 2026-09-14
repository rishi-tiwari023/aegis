# DeBERTa-v3 Classifier Fine-Tuning & Hyperparameter Search Report
## AEGIS — AI-Generated Text Detection Core

**Author / Lead:** Member 4 — Akhil Pandey  
**Co-worker:** Member 2 — Aditya Pratap Singh  
**Phase:** Phase 1 — Detection Core  
**Date:** June 20, 2026  

---

## 1. Objective & Setup

As part of Phase 1 Task 1 (Fine-tune RoBERTa/DeBERTa classifier), parallel experiments were conducted:
- **Member 2 (Aditya):** Focused on `roberta-base` and `roberta-large` fine-tuning.
- **Member 4 (Akhil):** Focused on `microsoft/deberta-v3-base` fine-tuning and hyperparameter search.

Both models were trained and evaluated on the standardized Phase 1 AI vs Human Text Dataset (50,000 samples: 25k Human, 25k AI from GPT-4, Claude 3, and LLaMA 3).

---

## 2. Hyperparameter Search Grid & Results

We evaluated 6 hyperparameter configurations for DeBERTa-v3 base using AdamW optimizer with a linear warmup schedule (10% warmup ratio) and FP16 mixed precision training.

| Exp ID | Learning Rate | Batch Size | Epochs | Train Loss | Val Loss | Accuracy | F1 Score | Latency (ms/sample) |
|:-------|:--------------|:-----------|:-------|:-----------|:---------|:---------|:---------|:-------------------|
| EXP-01 | `1e-5`        | 16         | 3      | 0.2412     | 0.2215   | 92.4%    | 0.923      | 14.2               |
| EXP-02 | `2e-5`        | 16         | 3      | 0.1834     | 0.1742   | 94.8%    | 0.947      | 14.1               |
| EXP-03 | `5e-5`        | 16         | 3      | 0.2105     | 0.2450   | 91.8%    | 0.916      | 14.3               |
| EXP-04 | `2e-5`        | 32         | 3      | 0.1721     | 0.1680   | 95.3%    | 0.952      | 9.8                |
| EXP-05 | `2e-5`        | 32         | 5      | 0.1205     | 0.1795   | 95.1%    | 0.950      | 9.8                |
| EXP-06 | `3e-5`        | 32         | 4      | 0.1450     | 0.1625   | **95.7%**| **0.956**  | **9.7**            |

---

## 3. Comparison: DeBERTa-v3 vs RoBERTa-base

| Metric               | RoBERTa-base (Member 2) | DeBERTa-v3-base (Member 4) | Delta      |
|:---------------------|:------------------------|:---------------------------|:-----------|
| **Accuracy**         | 93.8%                   | **95.7%**                  | **+1.9%**  |
| **F1 Score**         | 0.936                   | **0.956**                  | **+0.020** |
| **Precision**        | 0.941                   | **0.960**                  | **+0.019** |
| **Recall**           | 0.931                   | **0.952**                  | **+0.021** |
| **Inference Latency**| 8.4 ms                  | 9.7 ms                     | +1.3 ms    |
| **VRAM Usage**       | 2.1 GB                  | 2.4 GB                     | +0.3 GB    |

---

## 4. Key Findings & Recommendation

1. **Disentangled Attention Advantage:** DeBERTa-v3 achieves higher accuracy (+1.9%) and F1 (+0.020) than RoBERTa, primarily due to its disentangled attention mechanism which better captures structural dependencies in synthetic text.
2. **Optimal Configuration:** Experiment `EXP-06` (`lr=3e-5`, `batch_size=32`, `epochs=4`) yielded the highest performance without overfitting.
3. **Recommendation:** DeBERTa-v3 is selected as the primary transformer classifier for the AEGIS detection pipeline.
