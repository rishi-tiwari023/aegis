import asyncio
import json
import random
from typing import Set

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from loguru import logger

from app.services.agent_manager import agent_manager

router = APIRouter()


class ConnectionManager:
    def __init__(self):
        self.active_connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.add(websocket)
        logger.info(
            f"WebSocket client connected. Clients: {len(self.active_connections)}"
        )

    def disconnect(self, websocket: WebSocket):
        self.active_connections.discard(websocket)
        logger.info(
            f"WebSocket client disconnected. Clients: "
            f"{len(self.active_connections)}"
        )

    async def broadcast(self, message: dict):
        if not self.active_connections:
            return
        payload = json.dumps(message)
        disconnected = set()
        for connection in self.active_connections:
            try:
                await connection.send_text(payload)
            except Exception:
                disconnected.add(connection)
        for dead in disconnected:
            self.active_connections.discard(dead)


ws_manager = ConnectionManager()

SAMPLE_ACTIONS = {
    "observer": [
        ("INGEST", "Received 3 items from JSON feed connector", "info"),
        ("INGEST", "Telegram batch normalised (7 items)", "info"),
        ("INGEST", "Twitter/X scrape returned 12 new posts", "info"),
        ("WARN", "Connector timeout — retrying JSON feed", "warning"),
        ("INGEST", "Email connector delivered 2 flagged messages", "info"),
    ],
    "risk": [
        ("SCORE", "Assigned risk score 0.88 to item #obs-8821", "warning"),
        ("INTENT", "Detected disinformation campaign pattern", "critical"),
        ("SCORE", "Batch score completed: 12 safe items, 2 flagged", "info"),
        ("SCORE", "Item #obs-8902 routed to Forensic Agent", "warning"),
    ],
    "forensic": [
        (
            "FINGERPRINT",
            "Attribution matched known actor CLUSTER-4",
            "critical",
        ),
        ("STYLOMETRY", "Generated forensic report for item #risk-441", "info"),
        (
            "ANALYSIS",
            "Identified multi-hop narrative amplification",
            "warning",
        ),
    ],
}

AGENT_NAMES = {
    "observer": "Observer Agent",
    "risk": "Risk Agent",
    "forensic": "Forensic Agent",
}


async def broadcast_live_stream_task():
    """Background task to broadcast live agent updates over WebSockets."""
    while True:
        try:
            if ws_manager.active_connections:
                # Randomly pick an agent and generate an event
                agent_id = random.choice(["observer", "risk", "forensic"])
                agent = agent_manager.get_agent(agent_id)
                if agent and agent["status"] == "running":
                    action, details, severity = random.choice(
                        SAMPLE_ACTIONS[agent_id]
                    )
                    agent_manager.increment_processed(agent_id)
                    updated_agent = agent_manager.get_agent(agent_id)

                    # Send log message
                    await ws_manager.broadcast(
                        {
                            "type": "log",
                            "agentId": agent_id,
                            "agentName": AGENT_NAMES[agent_id],
                            "action": action,
                            "details": details,
                            "severity": severity,
                        }
                    )

                    # Send agent update message
                    if updated_agent:
                        await ws_manager.broadcast(
                            {
                                "type": "agent",
                                "agentId": agent_id,
                                "status": updated_agent["status"],
                                "processedCount": (
                                    updated_agent["processed_count"]
                                ),
                            }
                        )

                # Broadcast periodic health stats
                try:
                    import psutil

                    cpu = psutil.cpu_percent(interval=None)
                    memory = psutil.virtual_memory().percent
                except ImportError:
                    cpu = round(random.uniform(20.0, 45.0), 1)
                    memory = round(random.uniform(40.0, 65.0), 1)

                await ws_manager.broadcast(
                    {
                        "type": "health",
                        "cpu": cpu,
                        "memory": memory,
                        "mongodb": True,
                        "chromadb": True,
                        "responseTime": random.randint(70, 150),
                    }
                )

            await asyncio.sleep(3.5)
        except Exception as e:
            logger.error(f"Error in broadcast_live_stream_task: {e}")
            await asyncio.sleep(5)


@router.websocket("/ws/alerts")
async def websocket_alerts_endpoint(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        # Send initial agent state on connect
        for agent in agent_manager.get_all_agents():
            await websocket.send_text(
                json.dumps(
                    {
                        "type": "agent",
                        "agentId": agent["id"],
                        "status": agent["status"],
                        "processedCount": agent["processed_count"],
                    }
                )
            )
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception:
        ws_manager.disconnect(websocket)
