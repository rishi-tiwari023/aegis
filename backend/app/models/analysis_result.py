from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional

class AnalysisResultBase(BaseModel):
    input_text: str
    risk_score: float
    intent: str
    explanation: dict

class AnalysisResultCreate(AnalysisResultBase):
    pass

class AnalysisResult(AnalysisResultBase):
    id: str = Field(alias="_id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        populate_by_name = True
