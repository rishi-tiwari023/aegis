import time
from typing import Any, Dict, Optional

from fastapi import APIRouter, Query
from ml.gnn.graph_builder import PropagationGraphBuilder
from ml.gnn.model import PropagationGNN

router = APIRouter(tags=["GNN Propagation"])
builder = PropagationGraphBuilder()
gnn_model = PropagationGNN()


@router.get(
    "/propagation",
    summary="Get GNN propagation graph for threat narratives",
    response_model=Dict[str, Any],
)
async def get_propagation_graph(
    platform: Optional[str] = Query(
        None, description="Filter by platform (Telegram, Twitter, Email)"
    ),
    min_risk_score: float = Query(
        0.0, ge=0.0, le=100.0, description="Filter by minimum risk score"
    ),
):
    """
    Returns nodes and edges for D3.js interactive force-directed propagation.
    Phase 4 Task 1 API endpoint built by Member 4 (Akhil Pandey).
    """
    # Sample event feed data for GNN propagation visualization
    sample_events = [
        {
            "id": "evt_101",
            "content": (
                "ALERT: Deepfake phishing attempt detected "
                "targeting election officials."
            ),
            "risk_score": 88.5,
            "platform": "Twitter",
            "author_id": "actor_alpha",
            "cluster_id": 1,
            "timestamp": time.time() - 3600,
        },
        {
            "id": "evt_102",
            "content": (
                "REPOST: Deepfake phishing attempt detected "
                "targeting election officials."
            ),
            "risk_score": 85.0,
            "platform": "Twitter",
            "author_id": "actor_alpha",
            "cluster_id": 1,
            "timestamp": time.time() - 3000,
        },
        {
            "id": "evt_103",
            "content": (
                "Urgent update: Automated bot network "
                "amplifying disinfo campaign."
            ),
            "risk_score": 92.0,
            "platform": "Telegram",
            "author_id": "actor_beta",
            "cluster_id": 2,
            "timestamp": time.time() - 1800,
        },
        {
            "id": "evt_104",
            "content": "Factual debunk report issued by independent verifiers.",
            "risk_score": 15.0,
            "platform": "Telegram",
            "author_id": "verifier_org",
            "cluster_id": 3,
            "timestamp": time.time() - 900,
        },
    ]

    if platform:
        sample_events = [
            e
            for e in sample_events
            if e["platform"].lower() == platform.lower()
        ]

    graph_data = builder.build_graph(
        sample_events, min_risk_threshold=min_risk_score
    )
    community_info = gnn_model.detect_communities(graph_data)
    graph_data["communities"] = community_info

    return graph_data
