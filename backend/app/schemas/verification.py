from typing import Dict, List, Optional

from langdetect import LangDetectException, detect
from pydantic import BaseModel, Field, validator


class VerifyRequest(BaseModel):
    claim: str = Field(
        ..., min_length=10, max_length=5000, description="The claim to verify"
    )
    context: Optional[str] = Field(
        None, description="Optional context for the claim"
    )
    max_sources: Optional[int] = Field(
        5, description="Maximum number of sources to return"
    )

    @validator("claim")
    def validate_language(cls, v):
        try:
            lang = detect(v)
            if lang != "en":
                pass
        except LangDetectException:
            raise ValueError(
                "Could not detect language of the claim. Please provide clearer text."
            )
        return v


class VerifyResponse(BaseModel):
    verdict: str = Field(
        ..., description="Verdict: TRUE, FALSE, UNVERIFIED, PARTIALLY_TRUE"
    )
    confidence: float = Field(..., ge=0.0, le=1.0)
    evidence: List[Dict] = Field(default_factory=list)
    sources: List[Dict] = Field(default_factory=list)


class CounterNarrativeRequest(BaseModel):
    flagged_text: str = Field(..., min_length=10, max_length=5000)
    context: Optional[str] = None
    tone: Optional[str] = Field(
        "neutral", description="formal, neutral, persuasive"
    )

    @validator("tone")
    def validate_tone(cls, v):
        if v not in ["formal", "neutral", "persuasive"]:
            raise ValueError("Tone must be formal, neutral, or persuasive")
        return v


class CounterNarrativeResponse(BaseModel):
    counter_narrative: str
    citations: List[Dict] = Field(default_factory=list)
    evidence_strength: float = Field(..., ge=0.0, le=1.0)
