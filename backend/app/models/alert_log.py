from datetime import datetime

from pydantic import BaseModel, Field


class AlertLog(BaseModel):
    id: str = Field(alias="_id", default=None)
    threat_event_id: str
    alert_type: str
    severity: str
    message: str
    acknowledged: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True
        json_encoders = {datetime: lambda v: v.isoformat()}
