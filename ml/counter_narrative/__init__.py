from ml.counter_narrative.bedrock_client import BedrockClient
from ml.counter_narrative.config import CounterNarrativeConfig, config
from ml.counter_narrative.evidence import (normalize_search_results,
                                           prepare_evidence, rank_evidence,
                                           remove_duplicates)
from ml.counter_narrative.generator import CounterNarrativeGenerator
from ml.counter_narrative.prompts import (COUNTER_NARRATIVE_PROMPT,
                                          EVIDENCE_VERIFICATION_PROMPT,
                                          build_counter_narrative_prompt,
                                          build_evidence_verification_prompt)
from ml.counter_narrative.schemas import (Citation, CounterNarrativeResult,
                                          Evidence, EvidenceSet, SearchResult,
                                          VerificationResult,
                                          VerificationVerdict)
from ml.counter_narrative.search import BaseSearchProvider, search

__all__ = [
    "CounterNarrativeConfig",
    "config",
    "SearchResult",
    "Evidence",
    "EvidenceSet",
    "VerificationVerdict",
    "VerificationResult",
    "Citation",
    "CounterNarrativeResult",
    "BaseSearchProvider",
    "search",
    "normalize_search_results",
    "remove_duplicates",
    "rank_evidence",
    "prepare_evidence",
    "BedrockClient",
    "EVIDENCE_VERIFICATION_PROMPT",
    "COUNTER_NARRATIVE_PROMPT",
    "build_evidence_verification_prompt",
    "build_counter_narrative_prompt",
    "CounterNarrativeGenerator",
]
