"""Classic AI Search Algorithms: BFS, Uniform-Cost Search (UCS), Greedy Best-First, and A* Search."""

from __future__ import annotations

import heapq
import time
from collections import deque
from dataclasses import dataclass
from typing import Any

from agromind.search.graph import AgroRoadGraph


@dataclass
class SearchOutcome:
    algorithm: str
    found: bool
    start: str
    goal: str
    season: str
    path: list[str]
    hops: int
    raw_distance_km: float
    effective_cost: float
    nodes_expanded: int
    expansion_order: list[str]
    runtime_ms: float
    explanation: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "algorithm": self.algorithm,
            "found": self.found,
            "start": self.start,
            "goal": self.goal,
            "season": self.season,
            "path": self.path,
            "hops": self.hops,
            "raw_distance_km": round(self.raw_distance_km, 2),
            "effective_cost": round(self.effective_cost, 2),
            "nodes_expanded": self.nodes_expanded,
            "expansion_order": self.expansion_order,
            "runtime_ms": round(self.runtime_ms, 4),
            "explanation": self.explanation,
        }


def _path_metrics(graph: AgroRoadGraph, path: list[str], season: str) -> tuple[float, float]:
    raw_dist = 0.0
    eff_cost = 0.0
    for u, v in zip(path, path[1:]):
        edge = next(e for e in graph.neighbors(u) if e.target == v)
        raw_dist += edge.distance_km
        eff_cost += edge.cost(season)
    return raw_dist, eff_cost


def bfs_search(graph: AgroRoadGraph, start: str, goal: str, season: str = "dry") -> SearchOutcome:
    """Uninformed Breadth-First Search: minimizes number of intermediate hubs (hops)."""
    t0 = time.perf_counter()
    queue: deque[tuple[str, list[str]]] = deque([(start, [start])])
    visited: set[str] = {start}
    expanded: list[str] = []

    while queue:
        cur, path = queue.popleft()
        expanded.append(cur)
        if cur == goal:
            raw_d, eff_c = _path_metrics(graph, path, season)
            return SearchOutcome(
                algorithm="BFS",
                found=True,
                start=start,
                goal=goal,
                season=season,
                path=path,
                hops=len(path) - 1,
                raw_distance_km=raw_d,
                effective_cost=eff_c,
                nodes_expanded=len(expanded),
                expansion_order=expanded,
                runtime_ms=(time.perf_counter() - t0) * 1000,
                explanation="Uninformed FIFO queue search: minimizes road hops, ignoring road distance and muddy-season penalties.",
            )
        for edge in graph.neighbors(cur):
            if edge.target not in visited:
                visited.add(edge.target)
                queue.append((edge.target, [*path, edge.target]))

    return SearchOutcome("BFS", False, start, goal, season, [], 0, 0.0, 0.0, len(expanded), expanded, (time.perf_counter() - t0) * 1000, "No path found.")


def ucs_search(graph: AgroRoadGraph, start: str, goal: str, season: str = "dry") -> SearchOutcome:
    """Uniform-Cost Search (Dijkstra): expands lowest path cost g(n) first; guaranteed optimal."""
    t0 = time.perf_counter()
    pq: list[tuple[float, str, list[str]]] = [(0.0, start, [start])]
    best_g: dict[str, float] = {start: 0.0}
    expanded: list[str] = []

    while pq:
        g_cost, cur, path = heapq.heappop(pq)
        if g_cost > best_g.get(cur, float("inf")):
            continue
        expanded.append(cur)
        if cur == goal:
            raw_d, eff_c = _path_metrics(graph, path, season)
            return SearchOutcome(
                algorithm="UCS",
                found=True,
                start=start,
                goal=goal,
                season=season,
                path=path,
                hops=len(path) - 1,
                raw_distance_km=raw_d,
                effective_cost=eff_c,
                nodes_expanded=len(expanded),
                expansion_order=expanded,
                runtime_ms=(time.perf_counter() - t0) * 1000,
                explanation="Uniform-Cost Search expands nodes by cumulative g(n): optimal cost, but explores blindly in all directions.",
            )
        for edge in graph.neighbors(cur):
            nxt_g = g_cost + edge.cost(season)
            if nxt_g < best_g.get(edge.target, float("inf")):
                best_g[edge.target] = nxt_g
                heapq.heappush(pq, (nxt_g, edge.target, [*path, edge.target]))

    return SearchOutcome("UCS", False, start, goal, season, [], 0, 0.0, 0.0, len(expanded), expanded, (time.perf_counter() - t0) * 1000, "No path found.")


def greedy_best_first_search(graph: AgroRoadGraph, start: str, goal: str, season: str = "dry") -> SearchOutcome:
    """Greedy Best-First Search: expands lowest straight-line heuristic h(n); fast but not guaranteed optimal."""
    t0 = time.perf_counter()
    pq: list[tuple[float, str, list[str]]] = [(graph.haversine_km(start, goal), start, [start])]
    visited: set[str] = {start}
    expanded: list[str] = []

    while pq:
        _, cur, path = heapq.heappop(pq)
        expanded.append(cur)
        if cur == goal:
            raw_d, eff_c = _path_metrics(graph, path, season)
            return SearchOutcome(
                algorithm="Greedy Best-First",
                found=True,
                start=start,
                goal=goal,
                season=season,
                path=path,
                hops=len(path) - 1,
                raw_distance_km=raw_d,
                effective_cost=eff_c,
                nodes_expanded=len(expanded),
                expansion_order=expanded,
                runtime_ms=(time.perf_counter() - t0) * 1000,
                explanation="Greedy search follows straight-line h(n) only: expands very few nodes, but can pick muddy/suboptimal roads.",
            )
        for edge in graph.neighbors(cur):
            if edge.target not in visited:
                visited.add(edge.target)
                h = graph.haversine_km(edge.target, goal)
                heapq.heappush(pq, (h, edge.target, [*path, edge.target]))

    return SearchOutcome("Greedy Best-First", False, start, goal, season, [], 0, 0.0, 0.0, len(expanded), expanded, (time.perf_counter() - t0) * 1000, "No path found.")


def astar_search(graph: AgroRoadGraph, start: str, goal: str, season: str = "dry") -> SearchOutcome:
    """Informed A* Search: f(n) = g(n) + h(n) with admissible Haversine heuristic; optimal & efficient."""
    t0 = time.perf_counter()
    h0 = graph.haversine_km(start, goal)
    pq: list[tuple[float, float, str, list[str]]] = [(h0, 0.0, start, [start])]
    best_g: dict[str, float] = {start: 0.0}
    expanded: list[str] = []

    while pq:
        _, g_cost, cur, path = heapq.heappop(pq)
        if g_cost > best_g.get(cur, float("inf")):
            continue
        expanded.append(cur)
        if cur == goal:
            raw_d, eff_c = _path_metrics(graph, path, season)
            return SearchOutcome(
                algorithm="A*",
                found=True,
                start=start,
                goal=goal,
                season=season,
                path=path,
                hops=len(path) - 1,
                raw_distance_km=raw_d,
                effective_cost=eff_c,
                nodes_expanded=len(expanded),
                expansion_order=expanded,
                runtime_ms=(time.perf_counter() - t0) * 1000,
                explanation=(
                    f"A* Search minimizes f(n)=g(n)+h(n) using admissible Haversine h(n) <= true road cost. "
                    f"Guarantees optimal {season}-season transport cost while expanding fewer nodes than UCS."
                ),
            )
        for edge in graph.neighbors(cur):
            nxt_g = g_cost + edge.cost(season)
            if nxt_g < best_g.get(edge.target, float("inf")):
                best_g[edge.target] = nxt_g
                f_val = nxt_g + graph.haversine_km(edge.target, goal)
                heapq.heappush(pq, (f_val, nxt_g, edge.target, [*path, edge.target]))

    return SearchOutcome("A*", False, start, goal, season, [], 0, 0.0, 0.0, len(expanded), expanded, (time.perf_counter() - t0) * 1000, "No path found.")


def compare_all_algorithms(
    graph: AgroRoadGraph,
    start: str,
    goal: str,
    season: str = "dry",
) -> dict[str, Any]:
    if start not in graph.nodes:
        raise ValueError(f"Unknown origin hub '{start}'. Available: {sorted(graph.nodes)}")
    if goal not in graph.nodes:
        raise ValueError(f"Unknown destination hub '{goal}'. Available: {sorted(graph.nodes)}")

    results = [
        bfs_search(graph, start, goal, season),
        ucs_search(graph, start, goal, season),
        greedy_best_first_search(graph, start, goal, season),
        astar_search(graph, start, goal, season),
    ]
    optimal_cost = min(r.effective_cost for r in results if r.found)
    return {
        "start": start,
        "goal": goal,
        "season": season,
        "straight_line_h_km": graph.haversine_km(start, goal),
        "optimal_effective_cost": round(optimal_cost, 2),
        "recommended_algorithm": "A*",
        "comparisons": [
            {
                **r.to_dict(),
                "is_optimal_cost": abs(r.effective_cost - optimal_cost) < 1e-6,
            }
            for r in results
        ],
    }
