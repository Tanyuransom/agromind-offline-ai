"""End-to-End Automated Test Suite for AgroMind Local AI (Search, Expert System, ML & Offline API)."""

from __future__ import annotations

import json
import threading
import urllib.request
from pathlib import Path

from agromind.api.server import AgroMindEngineHub, create_agromind_server
from agromind.expert.engine import AgroExpertSystem
from agromind.ml.recommender import CropRecommenderEngine
from agromind.search.algorithms import astar_search, compare_all_algorithms, ucs_search
from agromind.search.graph import AgroRoadGraph
from agromind.search.planner import plan_crop_recovery


def test_haversine_heuristic_is_admissible_on_all_edges() -> None:
    g = AgroRoadGraph()
    for u, edges in g.adjacency.items():
        for edge in edges:
            h = g.haversine_km(u, edge.target)
            assert h <= edge.cost("dry") + 1e-6
            assert h <= edge.cost("rainy") + 1e-6


def test_astar_matches_ucs_optimal_cost_and_expands_no_more_nodes() -> None:
    g = AgroRoadGraph()
    for season in ("dry", "rainy"):
        ucs = ucs_search(g, "Nkambe", "Douala", season)
        astar = astar_search(g, "Nkambe", "Douala", season)
        assert ucs.found and astar.found
        assert abs(astar.effective_cost - ucs.effective_cost) < 1e-6
        assert astar.nodes_expanded <= ucs.nodes_expanded

    cmp = compare_all_algorithms(g, "Nkambe", "Douala", "rainy")
    assert len(cmp["comparisons"]) == 4


def test_state_space_astar_crop_recovery_planner() -> None:
    plan = plan_crop_recovery(
        has_pests=True,
        has_fungus=True,
        is_dry=False,
        low_nutrients=True,
        has_weeds=True,
        budget_fcfa=15000,
        organic_only=True,
    )
    assert plan["feasible_within_budget"] is True
    assert plan["total_cost_fcfa"] <= 15000
    assert all(s["organic"] for s in plan["steps"])


def test_expert_system_forward_chaining_and_trace() -> None:
    exp = AgroExpertSystem()
    res = exp.diagnose("maize", ["ragged_leaf_holes", "sawdust_frass_in_whorl", "caterpillars_visible"])
    assert res["top_diagnosis"] is not None
    assert res["top_diagnosis"]["rule_id"] == "R01"
    assert res["top_diagnosis"]["match_status"] == "FIRED_EXACT"
    assert any("R01" in line for line in res["reasoning_trace"])


def test_interpretable_ml_crop_recommender_accuracy_and_rule_path() -> None:
    ml = CropRecommenderEngine()
    assert ml.dt_cv_accuracy >= 0.85
    assert ml.knn_cv_accuracy >= 0.85

    rec = ml.recommend(N=60, P=35, K=60, ph=5.8, temperature_c=26.0, rainfall_mm=2100, humidity_pct=85)
    assert rec["recommended_crop"] == "Cocoa"
    assert len(rec["decision_tree_rule_path"]) >= 1


def test_offline_local_api_endpoints_and_sqlite_logging(tmp_path: Path) -> None:
    hub = AgroMindEngineHub(db_path=tmp_path / "test_history.db")
    server = create_agromind_server(host="127.0.0.1", port=0, hub=hub)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/v1/health", timeout=5) as r:
            health = json.loads(r.read().decode("utf-8"))
            assert health["offline_mode"] is True

        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/v1/diagnose",
            data=json.dumps({"crop": "cocoa", "symptoms": ["dark_brown_pod_lesions", "white_fungal_bloom_on_pods"]}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as r2:
            diag = json.loads(r2.read().decode("utf-8"))
            assert diag["top_diagnosis"]["rule_id"] == "R04"

        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/v1/history", timeout=5) as r3:
            hist = json.loads(r3.read().decode("utf-8"))
            assert len(hist["history"]) == 1
    finally:
        server.shutdown()
        server.server_close()
