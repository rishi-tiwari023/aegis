from typing import Any, Dict, List

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services.agent_manager import agent_manager

router = APIRouter()


class AgentControlRequest(BaseModel):
    agent_id: str


class AgentResponse(BaseModel):
    id: str
    name: str
    status: str
    is_processing: bool
    uptime_seconds: int
    last_activity: float
    processed_count: int


class AgentsStatusResponse(BaseModel):
    agents: List[AgentResponse]
    queue: Dict[str, Any]


@router.get("/status", response_model=AgentsStatusResponse)
async def get_agents_status():
    return {
        "agents": agent_manager.get_all_agents(),
        "queue": agent_manager.get_queue_status(),
    }


@router.post("/start", response_model=AgentResponse)
async def start_agent(request: AgentControlRequest):
    try:
        return agent_manager.start_agent(request.agent_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/stop", response_model=AgentResponse)
async def stop_agent(request: AgentControlRequest):
    try:
        return agent_manager.stop_agent(request.agent_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/restart", response_model=AgentResponse)
async def restart_agent(request: AgentControlRequest):
    try:
        return agent_manager.restart_agent(request.agent_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
