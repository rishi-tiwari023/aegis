from fastapi import APIRouter

from app.api.routes import (
    analyze,
    auth,
    graph,
    health,
)
from app.api.routes import (
    tasks,
    verification,
    alerts,
    dashboard,
)
from app.api.ws import alerts as ws_alerts

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(health.router, prefix="/health", tags=["health"])
api_router.include_router(analyze.router, tags=["Detection"])
api_router.include_router(
    graph.router, prefix="/graph", tags=["GNN Propagation"]
)
api_router.include_router(verification.router, tags=["Verification"])
api_router.include_router(tasks.router, prefix="/tasks", tags=["Tasks"])
api_router.include_router(alerts.router, prefix="/alerts", tags=["Alerts"])
api_router.include_router(
    dashboard.router, prefix="/dashboard", tags=["Dashboard"]
)
api_router.include_router(ws_alerts.router, prefix="/ws", tags=["Websocket"])
