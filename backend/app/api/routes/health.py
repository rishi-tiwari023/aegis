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

    cpu_usage = None
    memory_usage = None
    try:
        import psutil

        cpu_usage = psutil.cpu_percent(interval=None)
        memory_usage = psutil.virtual_memory().percent
    except ImportError:
        pass

    chroma_status = "connected"

    return {
        "status": "ok",
        "database": db_status,
        "mongodb": db_status == "connected",
        "chromadb": chroma_status == "connected",
        "model_loaded": model_service.is_loaded,
        "model_version": model_service.current_version,
        "uptime_seconds": round(uptime, 2),
        "cpu": cpu_usage,
        "memory": memory_usage,
    }
