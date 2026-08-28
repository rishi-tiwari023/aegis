from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class AgentDecision(BaseModel):
    agent_name: str
    action: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    details: Optional[Dict[str, Any]] = None


class ThreatEvent(BaseModel):
    id: str = Field(alias="_id", default=None)
    source: str
    content: str
    risk_score: float = Field(..., ge=0.0, le=1.0)
    intent: Optional[str] = None
    attribution: Optional[str] = None
    agent_decisions: List[AgentDecision] = Field(default_factory=list)
    status: str = Field(default="open")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True
        json_encoders = {datetime: lambda v: v.isoformat()}
