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
    granularity: str = "hourly",
    source: str | None = None,
    min_risk: float | None = None,
    max_risk: float | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
    persistence_service: PersistenceService = Depends(get_persistence_service),
) -> Dict[str, Any]:
    """Get temporal threat trend data for the dashboard."""
    trends = await persistence_service.get_trends(
        granularity=granularity,
        source=source,
        min_risk=min_risk,
        max_risk=max_risk,
        start_time=start_time,
        end_time=end_time,
    )
    return {
        "granularity": granularity,
        "trends": trends,
    }


@router.get("/heatmap", response_model=Dict[str, Any])
async def get_dashboard_heatmap(
    persistence_service: PersistenceService = Depends(get_persistence_service),
) -> Dict[str, Any]:
    """Get threat heatmap aggregation data."""
    return await persistence_service.get_heatmap()
