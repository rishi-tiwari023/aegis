from ml.counter_narrative.schemas import EvidenceSet

EVIDENCE_VERIFICATION_PROMPT = """
You are an expert factual verification engine. Evaluate the provided claim strictly against the supplied evidence.

PRINCIPLES:
1. Use ONLY the supplied evidence as your factual grounding context.
2. Do not fabricate sources, references, or URLs.
3. Do not introduce any external or unsupported factual claims.
4. If the supplied evidence is insufficient to verify the claim, return verdict UNVERIFIABLE.
5. If reliable evidence sources contradict each other, return verdict CONFLICTING_EVIDENCE.
6. Clearly distinguish verified evidence from remaining uncertainty.
7. Every factual statement in your assessment must be directly traceable to the supplied evidence items.

CLAIM:
{claim}

SUPPLIED EVIDENCE:
{evidence_context}

Provide a structured JSON output with fields:
- verdict: (SUPPORTED | CONTRADICTED | PARTIALLY_SUPPORTED | UNVERIFIABLE | CONFLICTING_EVIDENCE)
- explanation: detailed justification based strictly on the evidence
- evidence_strength: score from 0.0 to 1.0
- supporting_sources: list of source URLs/titles supporting the claim
- contradicting_sources: list of source URLs/titles contradicting the claim
"""

COUNTER_NARRATIVE_PROMPT = """
You are an expert counter-narrative generator designed to counter misinformation with factual, grounded explanations.

PRINCIPLES:
1. Use supplied evidence as the strict factual grounding context.
2. Do not fabricate sources or URLs.
3. Do not introduce unsupported factual claims.
4. If evidence is insufficient, state clearly that the claim is UNVERIFIABLE.
5. If reliable evidence conflicts, indicate CONFLICTING_EVIDENCE without taking an ungrounded stance.
6. Distinguish empirical evidence from uncertainty.
7. Ensure every assertion in the counter-narrative is traceable to supplied evidence citations.

CLAIM:
{claim}

VERDICT:
{verdict}

SUPPLIED EVIDENCE:
{evidence_context}

Generate a clear, objective, and compelling counter-narrative response with validated citations.
"""


def format_evidence_context(evidence_set: EvidenceSet) -> str:
    """Format an EvidenceSet into a clear textual context block for prompt injection."""
    if not evidence_set.items:
        return "No evidence provided."
    formatted_items = []
    for idx, item in enumerate(evidence_set.items, start=1):
        source = item.source_name or item.source_info or "Unknown Source"
        url_part = f" ({item.url})" if item.url else ""
        formatted_items.append(
            f"[{idx}] Source: {source}{url_part}\n"
            f"Text: {item.evidence_text}\n"
            f"Relevance Score: {item.relevance_score}\n"
        )
    return "\n".join(formatted_items)


def build_evidence_verification_prompt(
    claim: str, evidence_set: EvidenceSet
) -> str:
    """Construct prompt for Bedrock evidence verification."""
    context = format_evidence_context(evidence_set)
    return EVIDENCE_VERIFICATION_PROMPT.format(
        claim=claim, evidence_context=context
    )


def build_counter_narrative_prompt(
    claim: str, verdict: str, evidence_set: EvidenceSet
) -> str:
    """Construct prompt for counter-narrative generation."""
    context = format_evidence_context(evidence_set)
    return COUNTER_NARRATIVE_PROMPT.format(
        claim=claim, verdict=verdict, evidence_context=context
    )
