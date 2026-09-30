from datetime import datetime, timezone
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


class SearchResult(BaseModel):
    """Model representing a raw search result from real-time search."""

    title: str
    url: str
    source: str
    snippet: str
    published_at: Optional[datetime] = None
    retrieved_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class Evidence(BaseModel):
    """Model representing normalized evidence associated with a source."""

    source_info: str
    evidence_text: str
    relevance_score: float = Field(default=0.0, ge=0.0, le=1.0)
    recency_info: Optional[str] = None
    url: Optional[str] = None
    source_name: Optional[str] = None


class EvidenceSet(BaseModel):
    """Model representing a collection of evidence items associated with a claim."""

    claim: str
    items: List[Evidence] = Field(default_factory=list)
    retrieved_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class VerificationVerdict(str, Enum):
    """Supported verification verdicts for evidence assessment."""

    SUPPORTED = "SUPPORTED"
    CONTRADICTED = "CONTRADICTED"
    PARTIALLY_SUPPORTED = "PARTIALLY_SUPPORTED"
    UNVERIFIABLE = "UNVERIFIABLE"
    CONFLICTING_EVIDENCE = "CONFLICTING_EVIDENCE"


class VerificationResult(BaseModel):
    """Model representing the outcome of Bedrock evidence verification."""

    verdict: VerificationVerdict
    explanation: str
    evidence_strength: float = Field(default=0.0, ge=0.0, le=1.0)
    supporting_sources: List[str] = Field(default_factory=list)
    contradicting_sources: List[str] = Field(default_factory=list)


class Citation(BaseModel):
    """Model representing a validated source citation."""

    title: str
    url: str
    snippet: str
    source_name: Optional[str] = None


class CounterNarrativeResult(BaseModel):
    """Model representing the final Phase 2 counter-narrative output."""

    verdict: VerificationVerdict
    counter_narrative: str
    citations: List[Citation] = Field(default_factory=list)
    evidence_strength: float = Field(default=0.0, ge=0.0, le=1.0)
