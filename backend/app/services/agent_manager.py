import time
from typing import Any, Dict, List, Optional


class AgentManager:
    def __init__(self):
        self._start_time = time.time()
        self._agents: Dict[str, Dict[str, Any]] = {
            "observer": {
                "id": "observer",
                "name": "Observer Agent",
                "status": "running",
                "is_processing": True,
                "start_time": time.time() - 9240,
                "last_activity": time.time() - 15,
                "processed_count": 1842,
            },
            "risk": {
                "id": "risk",
                "name": "Risk Agent",
                "status": "running",
                "is_processing": True,
                "start_time": time.time() - 5400,
                "last_activity": time.time() - 10,
                "processed_count": 1204,
            },
            "forensic": {
                "id": "forensic",
                "name": "Forensic Agent",
                "status": "running",
                "is_processing": False,
                "start_time": time.time() - 3180,
                "last_activity": time.time() - 120,
                "processed_count": 387,
            },
        }
        self._queue = {"length": 12, "rate_per_min": 45, "capacity": 100}

    def get_all_agents(self) -> List[Dict[str, Any]]:
        now = time.time()
        agents_data = []
        for agent in self._agents.values():
            uptime = (
                int(now - agent["start_time"])
                if agent["status"] == "running"
                else 0
            )
            agents_data.append(
                {
                    "id": agent["id"],
                    "name": agent["name"],
                    "status": agent["status"],
                    "is_processing": agent["is_processing"],
                    "uptime_seconds": uptime,
                    "last_activity": agent["last_activity"],
                    "processed_count": agent["processed_count"],
                }
            )
        return agents_data

    def get_agent(self, agent_id: str) -> Optional[Dict[str, Any]]:
        agent = self._agents.get(agent_id)
        if not agent:
            return None
        now = time.time()
        uptime = (
            int(now - agent["start_time"])
            if agent["status"] == "running"
            else 0
        )
        return {
            "id": agent["id"],
            "name": agent["name"],
            "status": agent["status"],
            "is_processing": agent["is_processing"],
            "uptime_seconds": uptime,
            "last_activity": agent["last_activity"],
            "processed_count": agent["processed_count"],
        }

    def start_agent(self, agent_id: str) -> Optional[Dict[str, Any]]:
        if agent_id not in self._agents:
            raise ValueError(f"Agent {agent_id} not found")
        self._agents[agent_id]["status"] = "running"
        self._agents[agent_id]["is_processing"] = True
        self._agents[agent_id]["start_time"] = time.time()
        self._agents[agent_id]["last_activity"] = time.time()
        return self.get_agent(agent_id)

    def stop_agent(self, agent_id: str) -> Optional[Dict[str, Any]]:
        if agent_id not in self._agents:
            raise ValueError(f"Agent {agent_id} not found")
        self._agents[agent_id]["status"] = "idle"
        self._agents[agent_id]["is_processing"] = False
        return self.get_agent(agent_id)

    def restart_agent(self, agent_id: str) -> Optional[Dict[str, Any]]:
        if agent_id not in self._agents:
            raise ValueError(f"Agent {agent_id} not found")
        self._agents[agent_id]["status"] = "running"
        self._agents[agent_id]["is_processing"] = True
        self._agents[agent_id]["start_time"] = time.time()
        self._agents[agent_id]["last_activity"] = time.time()
        return self.get_agent(agent_id)

    def get_queue_status(self) -> Dict[str, Any]:
        return self._queue

    def increment_processed(self, agent_id: str):
        if (
            agent_id in self._agents
            and self._agents[agent_id]["status"] == "running"
        ):
            self._agents[agent_id]["processed_count"] += 1
            self._agents[agent_id]["last_activity"] = time.time()


agent_manager = AgentManager()
