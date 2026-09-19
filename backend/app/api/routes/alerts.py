from typing import Any, Dict

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class AcknowledgeRequest(BaseModel):
    notes: str = ""


@router.patch("/{alert_id}/acknowledge", response_model=Dict[str, Any])
async def acknowledge_alert(alert_id: str, payload: AcknowledgeRequest):
    """
    Acknowledge a specific alert.
    In a real implementation, this would update the alert status in the database.
    """
    return {
        "status": "success",
        "message": f"Alert {alert_id} acknowledged.",
        "alert_id": alert_id,
        "acknowledged": True,
        "notes": payload.notes,
    }
