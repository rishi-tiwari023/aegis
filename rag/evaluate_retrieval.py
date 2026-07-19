"""Evaluate retrieval against the five-article WHO pilot corpus."""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean

from rag.retrieval import Retriever

BASE_URL = "https://www.who.int/news-room/fact-sheets/detail/"

# Each question is paired with its relevant article.
# These are source-derived pilot labels, not an independent held-out benchmark.
QUESTION_GROUPS = {
    "infant-and-young-child-feeding": [
        "How soon after birth should breastfeeding begin?",
        "For how many months is exclusive breastfeeding recommended?",
        "When should complementary foods be introduced to infants?",
        "How many daily meals are recommended for babies aged six to eight months?",
        "How many daily meals are recommended for children aged nine to twenty-three months?",
        "What does rooming-in mean in breastfeeding support?",
        "Should exclusively breastfed babies receive extra water?",
        "How should complementary food consistency change as a baby grows?",
        "Which maternal cancers are associated with lower risk after longer breastfeeding?",
        "What is the global exclusive breastfeeding target for 2030?",
    ],
    "obesity-and-overweight": [
        "How is body mass index calculated from weight and height?",
        "Which adult BMI thresholds define overweight and obesity?",
        "How is overweight defined for children aged five to nineteen?",
        "How is obesity defined for children younger than five?",
        "Which measurement besides BMI can help diagnose obesity?",
        "How many adults were living with obesity worldwide in 2022?",
        "What proportion of adults were overweight globally in 2022?",
        "How does an imbalance between energy intake and expenditure relate to obesity?",
        "What psychosocial consequences can childhood obesity have?",
        "What are the projected global economic costs of obesity in 2030?",
    ],
    "quality-health-services": [
        "How many deaths each year are attributed to poor quality care in low and middle income countries?",
        "What share of deaths from conditions requiring healthcare is linked to poor quality care in LMICs?",
        "What annual productivity losses are associated with inadequate quality of care?",
        "How many hospitalized patients acquire healthcare-associated infections in high income countries?",
        "What proportion of patients with chronic conditions distrust their healthcare system?",
        "How should national quality policies align with broader health planning?",
        "What information is needed to monitor progress in quality of care?",
        "How do adverse event reporting systems support improvements in healthcare quality?",
        "What role does primary health care play in improving trust in health systems?",
        "How does WHO support infection prevention and control to improve quality of care?",
    ],
    "hiv-aids": [
        "Which cells does HIV target in the immune system?",
        "How are HIV infection and AIDS related?",
        "Can HIV spread through hugging or sharing food?",
        "Can people taking ART with an undetectable viral load transmit HIV sexually?",
        "What CD4 cell count defines advanced HIV disease in adults?",
        "What symptoms can occur in the first weeks after HIV infection?",
        "Why is confirmatory testing needed after an HIV test?",
        "What is the antibody window period in HIV testing?",
        "Why do infants younger than eighteen months need virological HIV testing?",
        "What is the difference between HIV PrEP and PEP?",
    ],
    "human-rights-and-health": [
        "What are the four core components of the right to health?",
        "What are the four dimensions of accessibility in the right to health?",
        "What does acceptability mean for health services under a human rights approach?",
        "How does the right to health address non-consensual medical experimentation?",
        "What does progressive realization mean for health-related human rights?",
        "Which health-related human rights obligations have immediate effect?",
        "Why should health planning address power imbalances in public participation?",
        "What accountability mechanisms can enforce health-related human rights?",
        "How do intersecting forms of discrimination affect health inequalities?",
        "Which article of the International Covenant on Economic Social and Cultural Rights concerns health?",
    ],
}

# No answer is supplied by the five indexed WHO articles.
# These assess abstention on this corpus, not whether an answer exists elsewhere.
OUT_OF_SCOPE = [
    "How do I replace a motorcycle clutch?",
    "Who won the 2024 Formula One championship?",
    "How do I configure a PostgreSQL replication slot?",
    "What is the capital of Mongolia?",
    "How do I renew an Indian passport?",
    "How do I calculate the orbital period of a satellite?",
    "What is the recommended treatment regimen for malaria?",
    "What is the childhood measles vaccination schedule?",
    "What dose of levothyroxine treats hypothyroidism?",
    "How is a torn anterior cruciate ligament repaired?",
]


def build_cases() -> list[dict]:
    cases = []

    for slug, questions in QUESTION_GROUPS.items():
        for question in questions:
            cases.append(
                {
                    "id": f"q{len(cases) + 1:03d}",
                    "query": question,
                    "relevant_urls": [BASE_URL + slug],
                    "category": slug,
                }
            )

    for question in OUT_OF_SCOPE:
        cases.append(
            {
                "id": f"q{len(cases) + 1:03d}",
                "query": question,
                "relevant_urls": [],
                "category": "out_of_scope",
            }
        )

    return cases


def summarize_results(results: list[dict]) -> list[dict]:
    """Keep ranking and provenance without copying article text."""
    return [
        {
            "rank": rank,
            "chunk_id": item["metadata"].get("chunk_id"),
            "source_url": item["metadata"].get("source_url"),
            "title": item["metadata"].get("title"),
            "score": float(item["score"]),
        }
        for rank, item in enumerate(results, start=1)
    ]


def recall(results: list[dict], relevant: set[str]) -> float:
    found = {item["metadata"].get("source_url") for item in results}
    return len(found & relevant) / len(relevant)


def reciprocal_rank(results: list[dict], relevant: set[str]) -> float:
    for rank, item in enumerate(results, start=1):
        if item["metadata"].get("source_url") in relevant:
            return 1.0 / rank
    return 0.0


def evaluate(retriever: Retriever, cases: list[dict]) -> dict:
    # Refuse to evaluate against a missing or different article set.
    stored = retriever.collection.get(include=["metadatas"])
    indexed_urls = {
        metadata.get("source_url")
        for metadata in stored["metadatas"]
        if metadata and metadata.get("source_url")
    }
    expected_urls = {BASE_URL + slug for slug in QUESTION_GROUPS}

    if indexed_urls != expected_urls:
        raise ValueError(
            "This pilot requires exactly the five WHO articles. "
            f"Missing: {sorted(expected_urls - indexed_urls)}; "
            f"Unexpected: {sorted(indexed_urls - expected_urls)}"
        )

    rows = []

    for index, case in enumerate(cases, start=1):
        start = time.perf_counter()
        results_5 = retriever.retrieve(case["query"], top_k=5)
        seconds_5 = time.perf_counter() - start

        start = time.perf_counter()
        results_10 = retriever.retrieve(case["query"], top_k=10)
        seconds_10 = time.perf_counter() - start

        relevant = set(case["relevant_urls"])
        row = {
            **case,
            "seconds_at_5": seconds_5,
            "seconds_at_10": seconds_10,
            "results_at_5": summarize_results(results_5),
            "results_at_10": summarize_results(results_10),
        }

        if relevant:
            row.update(
                {
                    "recall_at_5": recall(results_5, relevant),
                    "recall_at_10": recall(results_10, relevant),
                    "reciprocal_rank_at_10": reciprocal_rank(results_10, relevant),
                    "abstained_at_5": not results_5,
                }
            )
            outcome = f"R@5={row['recall_at_5']:.2f} " f"R@10={row['recall_at_10']:.2f}"
        else:
            row["correct_abstention_at_5"] = not results_5
            row["correct_abstention_at_10"] = not results_10
            outcome = (
                "correct abstention"
                if not results_5
                else "returned evidence for out-of-scope query"
            )

        rows.append(row)
        print(f"[{index}/{len(cases)}] {case['id']}: {outcome}")

    answerable = [row for row in rows if row["relevant_urls"]]
    unanswerable = [row for row in rows if not row["relevant_urls"]]

    metrics = {
        "mrr_at_10": mean(row["reciprocal_rank_at_10"] for row in answerable),
        "recall_at_5": mean(row["recall_at_5"] for row in answerable),
        "recall_at_10": mean(row["recall_at_10"] for row in answerable),
        "answerable_abstention_rate_at_5": mean(
            row["abstained_at_5"] for row in answerable
        ),
        "out_of_scope_abstention_rate_at_5": mean(
            row["correct_abstention_at_5"] for row in unanswerable
        ),
        "out_of_scope_abstention_rate_at_10": mean(
            row["correct_abstention_at_10"] for row in unanswerable
        ),
    }

    failures = [
        row["id"]
        for row in rows
        if (
            row["relevant_urls"] and (row["recall_at_5"] < 1 or row["recall_at_10"] < 1)
        )
        or (
            not row["relevant_urls"]
            and (
                not row["correct_abstention_at_5"]
                or not row["correct_abstention_at_10"]
            )
        )
    ]

    dataset_json = json.dumps(cases, ensure_ascii=False, sort_keys=True).encode("utf-8")

    return {
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "dataset_sha256": hashlib.sha256(dataset_json).hexdigest(),
        "collection": retriever.collection.name,
        "collection_records": retriever.collection.count(),
        "indexed_urls": sorted(indexed_urls),
        "answerable_queries": len(answerable),
        "out_of_scope_queries": len(unanswerable),
        "min_similarity": retriever.min_similarity,
        "diversity_weight": retriever.diversity_weight,
        "protocol": {
            "relevance_unit": "article source URL",
            "rank_unit": "returned chunk, including repeated article URLs",
            "cutoffs": "separate retrieve(top_k=5) and retrieve(top_k=10)",
            "ranking_metrics": "macro averages over answerable queries only",
            "latency": "includes first-use loading; not a controlled benchmark",
            "limitation": (
                "Source-derived five-article pilot. Retrieving any chunk "
                "from a labeled article counts as a hit; this does not "
                "prove the chunk answers the question."
            ),
        },
        "metrics": metrics,
        "failure_ids": failures,
        "queries": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("rag/evaluation_results/who_pilot.json"),
    )
    args = parser.parse_args()

    # Use the existing defaults without tuning them on evaluation results.
    report = evaluate(Retriever(), build_cases())

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print("\nPilot metrics")
    for name, value in report["metrics"].items():
        print(f"{name}: {value:.4f}")

    print("Queries needing review:", report["failure_ids"])
    print("Report saved:", args.output)


if __name__ == "__main__":
    main()
