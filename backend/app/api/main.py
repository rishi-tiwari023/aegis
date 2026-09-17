from fastapi import APIRouter

from app.api.routes import (
    agents,
    analyze,
    auth,
    graph,
    health,
    tasks,
    verification,
)

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(health.router, prefix="/health", tags=["health"])
api_router.include_router(analyze.router, tags=["Detection"])
api_router.include_router(
    graph.router, prefix="/graph", tags=["GNN Propagation"]
)
api_router.include_router(verification.router, tags=["Verification"])
api_router.include_router(tasks.router, prefix="/tasks", tags=["Tasks"])
api_router.include_router(agents.router, prefix="/agents", tags=["Agents"])
