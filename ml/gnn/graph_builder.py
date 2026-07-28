"""
Propagation Graph Construction Pipeline
Phase 4 Task 1 deliverable by Member 4 (Akhil Pandey)

Converts raw social media / email threat events into structured node-edge graph topologies
suitable for GNN inference and D3.js visualization.
"""

import time
from typing import Any, Dict, List, Tuple


class PropagationGraphBuilder:
    """
    Builds graph network structures from threat events.
    """

    def __init__(self):
        self.edge_types = ["REPOST", "REPLY", "QUOTE", "SIMILAR_CONTENT"]

    def build_graph(
        self, events: List[Dict[str, Any]], min_risk_threshold: float = 0.0
    ) -> Dict[str, Any]:
        """
        Converts event records into a D3.js force-directed graph structure.
        """
        nodes = []
        edges = []
        node_map = {}

        filtered_events = [
            e for e in events if e.get("risk_score", 0) >= min_risk_threshold
        ]

        # Construct Node objects
        for idx, event in enumerate(filtered_events):
            node_id = str(event.get("id", f"node_{idx}"))
            cluster_id = event.get("cluster_id", (idx % 3) + 1)

            node_data = {
                "id": node_id,
                "label": event.get("content", f"Event {node_id}")[:40] + "...",
                "full_text": event.get("content", ""),
                "risk_score": event.get("risk_score", 50),
                "platform": event.get("platform", "Telegram"),
                "author_id": event.get("author_id", f"user_{idx}"),
                "timestamp": event.get("timestamp", time.time()),
                "cluster_id": cluster_id,
            }
            nodes.append(node_data)
            node_map[node_id] = idx

        # Construct Edge relationships
        for i, source_node in enumerate(nodes):
            for j, target_node in enumerate(nodes):
                if i >= j:
                    continue

                # Add relationships based on shared author, platform, or content similarity
                same_author = source_node["author_id"] == target_node["author_id"]
                same_platform = source_node["platform"] == target_node["platform"]
                risk_delta = abs(source_node["risk_score"] - target_node["risk_score"])

                if same_author:
                    edges.append(
                        {
                            "source": source_node["id"],
                            "target": target_node["id"],
                            "type": "REPOST",
                            "weight": 0.95,
                        }
                    )
                elif same_platform and risk_delta < 15:
                    edges.append(
                        {
                            "source": source_node["id"],
                            "target": target_node["id"],
                            "type": "SIMILAR_CONTENT",
                            "weight": round(max(0.3, 1.0 - (risk_delta / 50.0)), 2),
                        }
                    )

        return {
            "nodes": nodes,
            "edges": edges,
            "stats": {"total_nodes": len(nodes), "total_edges": len(edges)},
        }
