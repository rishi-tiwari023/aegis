import logging

from langgraph.graph import END, StateGraph

from app.agents.nodes import forensic_node, observer_node, risk_node
from app.agents.state import AgentState

logger = logging.getLogger(__name__)


def route_based_on_risk(state: AgentState) -> str:
    """
    Conditional routing logic based on the calculated risk_score.
    """
    risk_score = state.get("risk_score", 0.0)

    if risk_score < 0.3:
        logger.info(f"Risk score {risk_score} < 0.3: Routing to archive (END)")
        return "archive"
    elif risk_score < 0.7:
        logger.info(f"Risk score {risk_score} < 0.7: Routing to review (END)")
        return "review"
    else:
        logger.info(
            f"Risk score {risk_score} >= 0.7: Routing to forensic_node"
        )
        return "forensic"


workflow = StateGraph(AgentState)

workflow.add_node("observer", observer_node)
workflow.add_node("risk", risk_node)
workflow.add_node("forensic", forensic_node)

workflow.set_entry_point("observer")
workflow.add_edge("observer", "risk")

workflow.add_conditional_edges(
    "risk",
    route_based_on_risk,
    {"archive": END, "review": END, "forensic": "forensic"},
)

workflow.add_edge("forensic", END)

app = workflow.compile()
