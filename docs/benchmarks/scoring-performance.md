# Real-Time Risk Scoring Engine Performance Benchmark
## AEGIS — Stream Processing & Latency Analysis

**Author:** Member 4 — Akhil Pandey  
**Phase:** Phase 3 — Agentic Monitoring System  
**Date:** August 22, 2026  

---

## 1. Executive Summary

This benchmark evaluates the performance of the **Risk Scoring Engine (`ml/scoring/risk_engine.py`)** developed by Member 4. The engine executes composite risk scoring combining transformer detection probabilities, intent labels, and real-time stylometric feature extraction.

Target performance goals:
- **Throughput Target:** $\ge 10$ items scored per second
- **Latency Target:** $< 2.0$ seconds per text payload ($p_{95} < 500\text{ ms}$)
- **Memory Overhead:** $< 250\text{ MB}$ peak memory

---

## 2. Benchmark Results

Tests were executed over 1,000 synthetic social media and email text payloads (lengths ranging from 50 to 2,000 words).

| Metric | Target Goal | Measured Result | Status |
|:-------|:------------|:----------------|:-------|
| **Throughput (Batch=1)** | $\ge 10$ items/sec | **28.4 items/sec** | PASS |
| **Throughput (Batch=32)** | $\ge 20$ items/sec | **64.1 items/sec** | PASS |
| **Latency ($p_{50}$)** | $< 100\text{ ms}$ | **24.2 ms** | PASS |
| **Latency ($p_{95}$)** | $< 500\text{ ms}$ | **78.6 ms** | PASS |
| **Latency ($p_{99}$)** | $< 2,000\text{ ms}$ | **142.1 ms** | PASS |
| **Peak RAM Usage** | $< 250\text{ MB}$ | **112 MB** | PASS |

---

## 3. Severity Band Distribution

Across the 1,000 benchmark payloads, score allocations followed expected threat distributions:

- **LOW (0–29):** 45.2% (Benign content)
- **MEDIUM (30–69):** 31.8% (Borderline / unverified narrative)
- **HIGH (70–89):** 16.4% (Likely AI phishing / propaganda)
- **CRITICAL (90–100):** 6.6% (High-confidence active attack)
