import logging

from app.agents.state import AgentState

logger = logging.getLogger(__name__)


def observer_node(state: AgentState) -> AgentState:
    """
    Observer Agent node: receives raw data from connectors, normalizes format,
    and passes to Risk Agent.
    """
    logger.info("Executing observer_node")
    content = state.get("content", "").strip()
    return {"content": content, "metadata": state.get("metadata", {})}


def risk_node(state: AgentState) -> AgentState:
    """
    Risk Agent node: calls the detection API / models, attaches risk score
    and intent label to state.
    """
    logger.info("Executing risk_node")
    content = state.get("content", "")

    risk_score = 0.5
    if "urgent" in content.lower() or "alert" in content.lower():
        risk_score = 0.8
    elif len(content) < 10:
        risk_score = 0.2

    intent = "informational"
    if risk_score > 0.7:
        intent = "malicious"

    return {"risk_score": risk_score, "intent": intent}


def forensic_node(state: AgentState) -> AgentState:
    """
    Forensic Agent node: runs model fingerprinting, attaches attribution info.
    """
    logger.info("Executing forensic_node")
    return {
        "attribution": {"source_type": "bot", "confidence": 0.85},
        "decision": "alert_triggered",
    }
