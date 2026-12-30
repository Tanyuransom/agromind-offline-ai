"""Cameroon Farm-to-Market Road Network Graph & Admissible Haversine Heuristic h(n)."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DEFAULT_NETWORK_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "agro_network.json"


@dataclass(frozen=True)
class RoadEdge:
    target: str
    distance_km: float
    road_type: str
    rainy_penalty: float

    def cost(self, season: str = "dry") -> float:
        if season.lower() == "rainy":
            return round(self.distance_km * self.rainy_penalty, 2)
        return float(self.distance_km)


class AgroRoadGraph:
    """Undirected weighted graph of Cameroon agricultural hubs with GPS coordinates."""

    def __init__(self, network_path: Path | None = None) -> None:
        self.path = network_path or DEFAULT_NETWORK_PATH
        raw = json.loads(self.path.read_text(encoding="utf-8"))
        self.metadata: dict[str, Any] = raw["metadata"]
        self.nodes: dict[str, dict[str, Any]] = raw["nodes"]
        self.adjacency: dict[str, list[RoadEdge]] = {name: [] for name in self.nodes}

        for edge in raw["edges"]:
            u, v = edge["from"], edge["to"]
            dist = float(edge["distance_km"])
            rtype = str(edge["road_type"])
            pen = float(edge["rainy_penalty"])
            self.adjacency[u].append(RoadEdge(v, dist, rtype, pen))
            self.adjacency[v].append(RoadEdge(u, dist, rtype, pen))

    def neighbors(self, node: str) -> list[RoadEdge]:
        return self.adjacency.get(node, [])

    def haversine_km(self, node_a: str, node_b: str) -> float:
        """Admissible & consistent heuristic h(n): straight-line great-circle distance <= road cost."""
        a = self.nodes[node_a]
        b = self.nodes[node_b]
        r = 6371.0
        lat1, lon1 = math.radians(a["lat"]), math.radians(a["lon"])
        lat2, lon2 = math.radians(b["lat"]), math.radians(b["lon"])
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
        return round(2 * r * math.asin(math.sqrt(h)), 2)

    def to_summary(self) -> dict[str, Any]:
        return {
            "metadata": self.metadata,
            "node_count": len(self.nodes),
            "nodes": [
                {"name": name, **info} for name, info in sorted(self.nodes.items())
            ],
        }
