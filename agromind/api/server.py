"""Local Offline REST API Server (Zero External Dependencies, OpenAPI 3.1 + SQLite + Dashboard)."""

from __future__ import annotations

import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from agromind.expert.engine import AgroExpertSystem
from agromind.ml.recommender import CropRecommenderEngine
from agromind.search.algorithms import compare_all_algorithms
from agromind.search.graph import AgroRoadGraph
from agromind.search.planner import plan_crop_recovery
from agromind.storage.db import OfflineAdvisoryStore

STATIC_DIR = Path(__file__).resolve().parent.parent / "web" / "static"

MIME_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".ico": "image/x-icon",
}

OPENAPI_SPEC: dict[str, Any] = {
    "openapi": "3.1.0",
    "info": {
        "title": "AgroMind Local AI — Offline E-Agriculture REST API",
        "version": "1.0.0",
        "description": "100% Offline Local AI API for Cameroon E-Agriculture: A*/UCS/BFS/Greedy Search, Forward-Chaining Expert System, and Interpretable Decision Tree + KNN Crop Recommendation.",
    },
    "paths": {
        "/api/v1/health": {"get": {"summary": "Check offline API status and loaded AI engines"}},
        "/api/v1/search/route": {"post": {"summary": "Compare BFS, UCS, Greedy Best-First, and A* on Cameroon agro-logistics graph"}},
        "/api/v1/search/plan": {"post": {"summary": "Run State-Space A* Crop Recovery Action Planner under budget constraints"}},
        "/api/v1/diagnose": {"post": {"summary": "Diagnose crop pest/disease via Forward-Chaining Expert System with reasoning trace"}},
        "/api/v1/recommend": {"post": {"summary": "Recommend optimal crop from soil & climate inputs with Decision Tree rule path"}},
        "/api/v1/history": {"get": {"summary": "Read offline SQLite advisory history log"}},
    },
}


class AgroMindEngineHub:
    """Holds all locally initialized AI engines and offline SQLite store."""

    def __init__(self, db_path: Path | None = None) -> None:
        self.graph = AgroRoadGraph()
        self.expert = AgroExpertSystem()
        self.recommender = CropRecommenderEngine()
        self.store = OfflineAdvisoryStore(db_path=db_path)


def create_agromind_server(
    host: str = "127.0.0.1",
    port: int = 8000,
    hub: AgroMindEngineHub | None = None,
) -> ThreadingHTTPServer:
    engines = hub or AgroMindEngineHub()

    class AgroHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            return

        def _send_json(self, data: Any, status: int = HTTPStatus.OK) -> None:
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _send_static(self, filename: str) -> None:
            fpath = (STATIC_DIR / filename).resolve()
            if not str(fpath).startswith(str(STATIC_DIR.resolve())) or not fpath.is_file():
                self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)
                return
            data = fpath.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", MIME_TYPES.get(fpath.suffix, "application/octet-stream"))
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:  # noqa: N802
            path = urlparse(self.path).path
            if path in ("/", "/index.html"):
                self._send_static("index.html")
                return
            if path in ("/styles.css", "/app.js", "/agromind_app.ico"):
                self._send_static(path.lstrip("/"))
                return
            if path == "/favicon.ico":
                self._send_static("agromind_app.ico")
                return
            if path == "/openapi.json":
                self._send_json(OPENAPI_SPEC)
                return
            if path == "/api/v1/health":
                self._send_json(
                    {
                        "status": "ok",
                        "offline_mode": True,
                        "network_hubs": len(engines.graph.nodes),
                        "expert_rules": len(engines.expert.rules),
                        "ml_training_samples": engines.recommender.sample_count,
                        "dt_5fold_cv_pct": round(engines.recommender.dt_cv_accuracy * 100, 2),
                        "knn_5fold_cv_pct": round(engines.recommender.knn_cv_accuracy * 100, 2),
                    }
                )
                return
            if path == "/api/v1/bootstrap":
                self._send_json(
                    {
                        "network": engines.graph.to_summary(),
                        "expert_catalog": engines.expert.catalog(),
                        "ml_benchmarks": {
                            "training_samples": engines.recommender.sample_count,
                            "dt_5fold_cv_pct": round(engines.recommender.dt_cv_accuracy * 100, 2),
                            "knn_5fold_cv_pct": round(engines.recommender.knn_cv_accuracy * 100, 2),
                            "feature_importances": engines.recommender.feature_importances,
                        },
                        "history": engines.store.recent(10),
                    }
                )
                return
            if path == "/api/v1/history":
                self._send_json({"history": engines.store.recent(20)})
                return
            self._send_json({"error": f"Unknown endpoint {path}"}, status=HTTPStatus.NOT_FOUND)

        def do_POST(self) -> None:  # noqa: N802
            path = urlparse(self.path).path
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError:
                self._send_json({"error": "Invalid JSON payload"}, status=HTTPStatus.BAD_REQUEST)
                return

            try:
                if path == "/api/v1/search/route":
                    start = str(payload.get("start", "Nkambe"))
                    goal = str(payload.get("goal", "Douala"))
                    season = str(payload.get("season", "rainy"))
                    res = compare_all_algorithms(engines.graph, start, goal, season)
                    engines.store.record(
                        path,
                        f"Route {start} -> {goal} ({season}): optimal {res['optimal_effective_cost']} km-eq",
                        payload,
                        res,
                    )
                    self._send_json(res)
                    return

                if path == "/api/v1/search/plan":
                    res = plan_crop_recovery(
                        has_pests=bool(payload.get("has_pests", False)),
                        has_fungus=bool(payload.get("has_fungus", False)),
                        is_dry=bool(payload.get("is_dry", False)),
                        low_nutrients=bool(payload.get("low_nutrients", False)),
                        has_weeds=bool(payload.get("has_weeds", False)),
                        budget_fcfa=int(payload.get("budget_fcfa", 15000)),
                        organic_only=bool(payload.get("organic_only", False)),
                    )
                    engines.store.record(
                        path,
                        f"A* Recovery Plan: {res['total_cost_fcfa']} FCFA ({len(res['steps'])} steps)",
                        payload,
                        res,
                    )
                    self._send_json(res)
                    return

                if path == "/api/v1/diagnose":
                    crop = str(payload.get("crop", "maize"))
                    symptoms = list(payload.get("symptoms", []))
                    res = engines.expert.diagnose(crop, symptoms)
                    top = res["top_diagnosis"]["diagnosis"] if res["top_diagnosis"] else "No rule matched"
                    engines.store.record(path, f"Diagnose {crop}: {top}", payload, res)
                    self._send_json(res)
                    return

                if path == "/api/v1/recommend":
                    res = engines.recommender.recommend(
                        N=float(payload.get("N", 85)),
                        P=float(payload.get("P", 60)),
                        K=float(payload.get("K", 85)),
                        ph=float(payload.get("ph", 5.8)),
                        temperature_c=float(payload.get("temperature_c", 18.5)),
                        rainfall_mm=float(payload.get("rainfall_mm", 1450)),
                        humidity_pct=float(payload.get("humidity_pct", 78)),
                    )
                    engines.store.record(
                        path,
                        f"Crop Recommend -> {res['recommended_crop']} (KNN: {res['knn_cross_check_crop']})",
                        payload,
                        res,
                    )
                    self._send_json(res)
                    return
            except (ValueError, KeyError, TypeError) as exc:
                self._send_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)
                return

            self._send_json({"error": f"Unknown POST endpoint {path}"}, status=HTTPStatus.NOT_FOUND)

    return ThreadingHTTPServer((host, port), AgroHandler)
