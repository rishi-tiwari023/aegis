from fastapi import APIRouter

from app.api.routes import analyze, auth, health, tasks, verification

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(health.router, prefix="/health", tags=["health"])
api_router.include_router(analyze.router, tags=["Detection"])
api_router.include_router(verification.router, tags=["Verification"])
api_router.include_router(tasks.router, prefix="/tasks", tags=["Tasks"])
