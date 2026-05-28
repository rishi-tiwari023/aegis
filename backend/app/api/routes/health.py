import time
from typing import Any, Dict

from fastapi import APIRouter

from app.db.mongodb import db

router = APIRouter()
start_time = time.time()


@router.get("/")
async def health_check() -> Dict[str, Any]:
    db_status = "connected" if db.client else "disconnected"
    uptime = time.time() - start_time

    return {
        "status": "ok",
        "database": db_status,
        "uptime_seconds": round(uptime, 2),
    }
