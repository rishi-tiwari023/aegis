import logging
from typing import Optional, List
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query

from app.api.ws.connection_manager import manager

logger = logging.getLogger(__name__)
router = APIRouter()


@router.websocket("/alerts")
async def websocket_alerts_endpoint(
    websocket: WebSocket,
    severities: Optional[str] = Query(
        None, description="Comma-separated list of severities to subscribe to"
    ),
):
    filters = None
    if severities:
        filters = [s.strip().upper() for s in severities.split(",")]

    await manager.connect(websocket, filters=filters)

    try:
        while True:
            data = await websocket.receive_text()
            logger.debug(f"Received WS message: {data}")
    except WebSocketDisconnect:
        manager.disconnect(websocket)
