# AEGIS — Project Timeline

**Duration:** May 24, 2026 → October 31, 2026 (~23 weeks)

---

## Phase 0 — Foundation & Research (May 24 – Jun 7) _[2 weeks]_

| Task                                             | Assigned To        | Details                                            |
| :----------------------------------------------- | :----------------- | :------------------------------------------------- |
| Repository setup, CI/CD, Docker scaffold         | Member 1           | Monorepo structure, linting, pre-commit hooks      |
| Dataset collection & curation (AI vs Human text) | Member 2, Member 3 | Deepfake Text, OpenWebText, GPT/Claude outputs     |
| Literature review & model benchmarking           | Member 4           | Survey RoBERTa, T5, DeBERTa for detection accuracy |
| Backend boilerplate (FastAPI + MongoDB)          | Member 1           | API skeleton, DB schemas, auth scaffold            |
| Frontend boilerplate (React + TailwindCSS)       | Member 5           | Project init, routing, design system tokens        |
| RAG knowledge-base sourcing                      | Member 3           | Identify & collect trusted fact-check datasets     |

**Milestone:** Dev environment fully operational, datasets ready, architecture finalized.

---

## Phase 1 — Detection Core (Jun 8 – Jul 12) _[5 weeks]_

| Task                                                | Assigned To        | Details                                            |
| :-------------------------------------------------- | :----------------- | :------------------------------------------------- |
| Fine-tune RoBERTa/DeBERTa classifier                | Member 2, Member 4 | Binary classification: AI-generated vs Human       |
| Stylometric feature extraction pipeline             | Member 4           | Entropy, token probability, perplexity features    |
| Intent classifier (Phishing / Propaganda / Neutral) | Member 2           | Multi-label classification head                    |
| Detection API endpoints                             | Member 1           | `/analyze`, `/batch-analyze` — FastAPI integration |
| Explainability (XAI) layer                          | Member 3           | SHAP/LIME explanations for risk scores             |
| Basic results UI page                               | Member 5           | Upload text → show risk score + explanation        |

**Milestone:** Working detection engine with ≥90% accuracy, exposed via API, viewable on frontend.

---

## Phase 2 — RAG Fact-Verification & Counter-Narratives (Jul 13 – Aug 9) _[4 weeks]_

| Task                                              | Assigned To        | Details                                            |
| :------------------------------------------------ | :----------------- | :------------------------------------------------- |
| ChromaDB vector store setup & ingestion           | Member 3           | Embed trusted sources into vector DB               |
| RAG retrieval pipeline                            | Member 3, Member 4 | Query → retrieve relevant docs → generate report   |
| Fact-Shield report generation                     | Member 4           | Structured output: claim vs evidence vs verdict    |
| Counter-narrative generator (LLaMA 3 / local LLM) | Member 2           | Evidence-based rebuttals using RAG context         |
| Verification API endpoints                        | Member 1           | `/verify`, `/counter-narrative`                    |
| Fact-Shield UI component                          | Member 5           | Display verification reports with source citations |

**Milestone:** End-to-end RAG pipeline: input suspicious text → get fact-check report + counter-narrative.

---

## Phase 3 — Agentic Monitoring System (Aug 10 – Sep 6) _[4 weeks]_

| Task                                          | Assigned To        | Details                                               |
| :-------------------------------------------- | :----------------- | :---------------------------------------------------- |
| LangGraph multi-agent architecture            | Member 1, Member 2 | Observer Agent, Risk Agent, Forensic Agent            |
| Data stream connectors (social media / email) | Member 1           | JSON feed ingestion, Telegram/Twitter scrapers        |
| Real-time risk scoring pipeline               | Member 4           | Continuous scoring of incoming data packets           |
| Forensic attribution & model fingerprinting   | Member 2, Member 3 | Stylometry + embedding similarity for model-family ID |
| Agent orchestration dashboard                 | Member 5           | Live agent status, processing queue, logs             |
| MongoDB logging & alert persistence           | Member 1           | Store threat events, agent decisions, audit trail     |

**Milestone:** Autonomous agents monitoring a live data stream, scoring threats, and attributing sources.

---

## Phase 4 — Dashboard & Integration (Sep 7 – Sep 27) _[3 weeks]_

| Task                                        | Assigned To        | Details                                         |
| :------------------------------------------ | :----------------- | :---------------------------------------------- |
| Threat Intelligence Dashboard (main view)   | Member 5           | Real-time threat feed, risk gauges, stats       |
| Heatmap & temporal trend charts             | Member 5, Member 3 | D3.js / Recharts visualizations                 |
| GNN-based propagation chain visualization   | Member 4           | Graph view of narrative spread & actor clusters |
| SOC alert engine (risk-based notifications) | Member 1           | Threshold alerts, recommended actions           |
| Blockchain audit trail (prototype)          | Member 2           | Tamper-proof log of shared intelligence         |
| Full API integration & end-to-end wiring    | Member 1, Member 5 | Connect all backend services to dashboard       |

**Milestone:** Fully integrated platform — detection, verification, monitoring, and visualization working together.

---

## Phase 5 — Testing, Documentation & Submission (Sep 28 – Oct 31) _[5 weeks]_

| Task                                            | Assigned To        | Details                                           |
| :---------------------------------------------- | :----------------- | :------------------------------------------------ |
| Unit & integration testing                      | Member 1, Member 4 | pytest (backend), Jest (frontend), API tests      |
| Model evaluation report (precision, recall, F1) | Member 2, Member 4 | Benchmark against GPTZero, OpenAI detector        |
| Security audit & edge-case hardening            | Member 1           | Input sanitization, rate limiting, error handling |
| User documentation & API docs                   | Member 3           | Setup guide, API reference, architecture docs     |
| Final project report & presentation             | Member 3, Member 5 | Synopsis, results, demo video                     |
| Demo preparation & dry runs                     | All Members        | End-to-end demo for evaluation panel              |
| Docker production build & deployment            | Member 1           | Containerized deployment-ready package            |
| README & repo cleanup                           | Member 5           | Final README, screenshots, badges                 |

**Milestone:** Project submitted, tested, documented, and demo-ready.

---

## Summary View

```
May 24 ──── Jun 7    Phase 0 : Foundation & Research         [2 wk]
Jun 8  ──── Jul 12   Phase 1 : Detection Core                [5 wk]
Jul 13 ──── Aug 9    Phase 2 : RAG Fact-Verification          [4 wk]
Aug 10 ──── Sep 6    Phase 3 : Agentic Monitoring             [4 wk]
Sep 7  ──── Sep 27   Phase 4 : Dashboard & Integration        [3 wk]
Sep 28 ──── Oct 31   Phase 5 : Testing, Docs & Submission     [5 wk]
```

---

## Member Role Summary

| Member       | Name   | Primary Responsibility                                   |
| :----------- | :----- | :------------------------------------------------------- |
| **Member 1** | Rishi  | Backend, DevOps, API design, agent connectors            |
| **Member 2** | Aditya | ML model training, fine-tuning, forensic attribution     |
| **Member 3** | Aryan  | RAG pipeline, vector DB, XAI, documentation              |
| **Member 4** | Akhil  | Feature engineering, GNN visualization, model evaluation |
| **Member 5** | Akhand | Frontend, dashboard, UI/UX, presentation                 |

---

## Team Reference

| Member   | Full Name           | Roll Number     | Branch |
| :------- | :------------------ | :-------------- | :----- |
| Member 1 | Rishi Tiwari        | `2301641720090` | CS-CYS |
| Member 2 | Aditya Pratap Singh | `2301641540014` | CS-DS  |
| Member 3 | Aaryan Pathak       | `2301641550002` | CS-IOT |
| Member 4 | Akhil Pandey        | `2301641540023` | CS-DS  |
| Member 5 | Akhand Shukla       | `2301641540022` | CS-DS  |

---

_This timeline will be updated as the project progresses._
