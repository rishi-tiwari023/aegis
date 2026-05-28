from typing import Any, Dict, List, Optional

import bleach
from pydantic import BaseModel, Field, validator


class AnalyzeOptions(BaseModel):
    include_xai: bool = False
    include_intent: bool = False


class AnalyzeRequest(BaseModel):
    text: str = Field(
        ..., min_length=10, max_length=10000, description="The text to analyze"
    )
    options: Optional[AnalyzeOptions] = Field(default_factory=AnalyzeOptions)

    @validator("text")
    def sanitize_text(cls, v):
        return bleach.clean(v, tags=[], attributes={}, strip=True)


class AnalyzeResponse(BaseModel):
    risk_score: float = Field(..., ge=0.0, le=1.0)
    label: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    intent: Optional[str] = None
    explanation: Optional[Dict[str, Any]] = None


class BatchAnalyzeRequest(BaseModel):
    texts: List[str] = Field(
        ..., min_items=1, max_items=50, description="List of texts to analyze"
    )
    options: Optional[AnalyzeOptions] = Field(default_factory=AnalyzeOptions)

    @validator("texts", each_item=True)
    def sanitize_texts(cls, v):
        return bleach.clean(v, tags=[], attributes={}, strip=True)

    @validator("texts")
    def validate_text_lengths(cls, v):
        for idx, text in enumerate(v):
            if len(text) < 10 or len(text) > 10000:
                raise ValueError(
                    f"Text at index {idx} must be between "
                    "10 and 10000 characters."
                )
        return v


class BatchAnalyzeResponseItem(BaseModel):
    success: bool
    result: Optional[AnalyzeResponse] = None
    error: Optional[str] = None
    code: Optional[str] = None
    details: Optional[Dict[str, Any]] = None
