from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class ThreatLogBase(BaseModel):
    content: str
    source: str
    risk_score: float
    label: str

class ThreatLogCreate(ThreatLogBase):
    pass

class ThreatLog(ThreatLogBase):
    id: str = Field(alias="_id")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        populate_by_name = True
