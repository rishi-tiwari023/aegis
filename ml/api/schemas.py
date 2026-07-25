from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator

from ml.counter_narrative.schemas import Citation, VerificationVerdict


class SearchType(str, Enum):
    WEB = "web"
    NEWS = "news"


class CounterNarrativeRequest(BaseModel):
    text: str = Field(..., description="Flagged text or claim to evaluate.")
    search_type: Optional[SearchType] = Field(
        default=SearchType.WEB, description="Search type: 'web' or 'news'."
    )
    max_results: Optional[int] = Field(
        default=5, ge=1, le=20, description="Maximum search results (1-20)."
    )
    region: Optional[str] = Field(
        default=None, description="Search region code (e.g. 'wt-wt', 'us-en')."
    )
    safesearch: Optional[str] = Field(
        default=None, description="Safesearch level ('strict', 'moderate', 'off')."
    )
    timelimit: Optional[str] = Field(
        default=None, description="Time limit for search (e.g. 'd', 'w', 'm', 'y')."
    )

    @field_validator("text")
    @classmethod
    def validate_text_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Claim text cannot be empty or whitespace only.")
        return v.strip()


class CounterNarrativeResponse(BaseModel):
    flagged_text: str
    verdict: VerificationVerdict
    counter_narrative: str
    citations: List[Citation] = Field(default_factory=list)
    evidence_strength: float = Field(default=0.0, ge=0.0, le=1.0)


class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorDetail
