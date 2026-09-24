import logging
from typing import Any, Dict, List

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.subscriptions: Dict[WebSocket, List[str]] = {}

    async def connect(self, websocket: WebSocket, filters: List[str] = None):
        await websocket.accept()
        self.active_connections.append(websocket)
        self.subscriptions[websocket] = filters or [
            "CRITICAL",
            "HIGH",
            "MEDIUM",
            "LOW",
        ]
        logger.info(
            f"WebSocket connected. Total connections: {len(self.active_connections)}"
        )

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        if websocket in self.subscriptions:
            del self.subscriptions[websocket]
        logger.info(
            f"WebSocket disconnected. Total connections: {len(self.active_connections)}"
        )

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast_alert(self, alert_data: Dict[str, Any]):
        severity = alert_data.get("severity")
        for connection in self.active_connections:
            subs = self.subscriptions.get(connection, [])
            if severity in subs:
                try:
                    await connection.send_json(alert_data)
                except Exception as e:
                    logger.error(f"Error broadcasting to WS connection: {e}")
                    self.disconnect(connection)


manager = ConnectionManager()
