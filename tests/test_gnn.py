"""
Unit tests for GNN Propagation Graph Pipeline
Phase 5 Task 1 deliverable by Member 4 (Akhil Pandey)
"""

from ml.gnn.graph_builder import PropagationGraphBuilder
from ml.gnn.model import PropagationGNN


def test_propagation_graph_builder():
    builder = PropagationGraphBuilder()
    events = [
        {"id": "e1", "content": "Narrative A", "risk_score": 80, "platform": "Twitter", "author_id": "u1"},
        {"id": "e2", "content": "Narrative B", "risk_score": 75, "platform": "Twitter", "author_id": "u1"}
    ]
    graph = builder.build_graph(events)

    assert "nodes" in graph
    assert "edges" in graph
    assert len(graph["nodes"]) == 2
    assert len(graph["edges"]) >= 1
    assert graph["edges"][0]["type"] == "REPOST"


def test_gnn_model_community_detection():
    gnn = PropagationGNN()
    graph_data = {
        "nodes": [
            {"id": "n1", "cluster_id": 1},
            {"id": "n2", "cluster_id": 1},
            {"id": "n3", "cluster_id": 2}
        ],
        "edges": []
    }
    res = gnn.detect_communities(graph_data)

    assert "clusters" in res
    assert res["num_clusters"] == 2
