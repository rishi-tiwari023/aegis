from typing import Any, Dict, TypedDict


class AgentState(TypedDict):
    """
    Shared state passed between agents in the LangGraph orchestration.
    """

    content: str
    source: str
    risk_score: float
    intent: str
    attribution: Dict[str, Any]
    decision: str
    metadata: Dict[str, Any]
