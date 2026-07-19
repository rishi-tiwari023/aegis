from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Query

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


@router.get("/trends", response_model=List[Dict[str, Any]])
async def get_dashboard_trends(
granularity: str = Query(
        default="daily", pattern="^(hourly|daily|weekly)$"
    ),
    source: str | None = None,
    min_risk: float | None = None,
    max_risk: float | None = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    limit: int = Query(default=30, ge=1, le=180),
    persistence_service: PersistenceService = Depends(get_persistence_service),
) -> List[Dict[str, Any]]:
    """Get chart-ready trend data for the dashboard."""
    series = await persistence_service.get_dashboard_trends(
        granularity=granularity,
        start_date=start_date,
        end_date=end_date,
        limit=limit,
    )
    return series

@router.get("/heatmap", response_model=Dict[str, Any])
async def get_dashboard_heatmap(
    persistence_service: PersistenceService = Depends(get_persistence_service),
) -> Dict[str, Any]:
    """Get threat heatmap aggregation data."""
    return await persistence_service.get_heatmap()