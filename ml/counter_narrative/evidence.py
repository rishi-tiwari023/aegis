from typing import List
from ml.counter_narrative.schemas import Evidence, EvidenceSet, SearchResult


def normalize_search_results(results: List[SearchResult]) -> List[Evidence]:
    """Convert raw search results into normalized Evidence objects."""
    evidence_list: List[Evidence] = []
    for item in results:
        evidence = Evidence(
            source_info=item.source or item.title,
            evidence_text=item.snippet,
            relevance_score=0.0,
            recency_info=item.published_at.isoformat() if item.published_at else None,
            url=item.url,
            source_name=item.source,
        )
        evidence_list.append(evidence)
    return evidence_list


def remove_duplicates(evidence_list: List[Evidence]) -> List[Evidence]:
    """Deduplicate evidence items based on URL or evidence text content."""
    seen_keys = set()
    unique_evidence: List[Evidence] = []
    for ev in evidence_list:
        key = ev.url or ev.evidence_text
        if key not in seen_keys:
            seen_keys.add(key)
            unique_evidence.append(ev)
    return unique_evidence


def rank_evidence(
    evidence_list: List[Evidence], claim: str
) -> List[Evidence]:
    """Rank evidence items by relevance score to the given claim."""
    return sorted(evidence_list, key=lambda ev: ev.relevance_score, reverse=True)


def prepare_evidence(
    results: List[SearchResult], claim: str
) -> EvidenceSet:
    """Normalize, deduplicate, and rank search results to produce a populated EvidenceSet."""
    normalized = normalize_search_results(results)
    deduped = remove_duplicates(normalized)
    ranked = rank_evidence(deduped, claim)
    return EvidenceSet(claim=claim, items=ranked)
