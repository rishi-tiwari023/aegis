from typing import Any, Dict, List

from fastapi import APIRouter, Depends

from app.api.deps import get_persistence_service
from app.models.threat_event import ThreatEvent
from app.services.persistence_service import PersistenceService

router = APIRouter()


@router.get("/stats", response_model=Dict[str, Any])
async def get_dashboard_stats(
    persistence_service: PersistenceService = Depends(get_persistence_service),
) -> Dict[str, Any]:
    """Get aggregated stats for the dashboard."""
    stats = await persistence_service.get_stats()
    return stats


@router.get("/threats", response_model=List[ThreatEvent])
async def get_dashboard_threats(
    limit: int = 100,
    persistence_service: PersistenceService = Depends(get_persistence_service),
) -> List[ThreatEvent]:
    """Get recent threats for the dashboard."""
    threats = await persistence_service.query_threats({}, limit=limit)
    return threats


@router.get("/trends", response_model=Dict[str, Any])
async def get_dashboard_trends(
    persistence_service: PersistenceService = Depends(get_persistence_service),
) -> Dict[str, Any]:
    """Get trends data (Placeholder, can be combined with stats)."""
    stats = await persistence_service.get_stats()
    return {"trends": stats.get("threats_per_hour", [])}
