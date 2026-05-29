import time
from typing import Any, Dict

from fastapi import APIRouter

from app.db.mongodb import db

router = APIRouter()
start_time = time.time()


@router.get("/")
async def health_check() -> Dict[str, Any]:
    from app.services.model_service import model_service

    db_status = "connected" if db.client else "disconnected"
    uptime = time.time() - start_time

    return {
        "status": "ok",
        "database": db_status,
        "model_loaded": model_service.is_loaded,
        "model_version": model_service.current_version,
        "uptime_seconds": round(uptime, 2),
    }
