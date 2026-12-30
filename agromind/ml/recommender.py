"""Offline White-Box Crop Recommender: Decision Tree (with Exact Rule Path) vs KNN Benchmark."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

DEFAULT_DATASET_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "crop_soil_dataset.csv"
FEATURE_NAMES = ["N", "P", "K", "ph", "temperature_c", "rainfall_mm", "humidity_pct"]


class CropRecommenderEngine:
    """Trains interpretable Decision Tree and KNN models locally on Cameroon agro-climate data."""

    def __init__(self, dataset_path: Path | None = None) -> None:
        self.path = dataset_path or DEFAULT_DATASET_PATH
        self.zone_by_crop: dict[str, str] = {}
        self.dt_model = DecisionTreeClassifier(max_depth=6, random_state=42)
        self.knn_model = make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=5))
        self.sample_count = 0
        self.dt_cv_accuracy = 0.0
        self.knn_cv_accuracy = 0.0
        self.feature_importances: dict[str, float] = {}
        self._train_offline()

    def _train_offline(self) -> None:
        X_rows: list[list[float]] = []
        y_rows: list[str] = []
        with self.path.open("r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                X_rows.append([float(row[col]) for col in FEATURE_NAMES])
                crop = row["crop"]
                y_rows.append(crop)
                self.zone_by_crop.setdefault(crop, row["zone"])

        X = np.array(X_rows, dtype=float)
        y = np.array(y_rows)
        self.sample_count = len(y_rows)

        cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
        self.dt_cv_accuracy = float(np.mean(cross_val_score(self.dt_model, X, y, cv=cv)))
        self.knn_cv_accuracy = float(np.mean(cross_val_score(self.knn_model, X, y, cv=cv)))

        self.dt_model.fit(X, y)
        self.knn_model.fit(X, y)
        self.feature_importances = {
            name: round(float(imp), 4)
            for name, imp in zip(FEATURE_NAMES, self.dt_model.feature_importances_)
        }

    def _extract_decision_path(self, x_vec: np.ndarray) -> list[str]:
        """Extract exact human-readable IF-THEN split path from root to leaf of Decision Tree."""
        tree = self.dt_model.tree_
        node_indicator = self.dt_model.decision_path(x_vec)
        node_ids = node_indicator.indices[node_indicator.indptr[0] : node_indicator.indptr[1]]
        steps: list[str] = []
        for nid in node_ids:
            feat_idx = int(tree.feature[nid])
            if feat_idx < 0:
                continue  # leaf node
            fname = FEATURE_NAMES[feat_idx]
            thresh = float(tree.threshold[nid])
            val = float(x_vec[0, feat_idx])
            op = "<=" if val <= thresh else ">"
            steps.append(f"{fname} {op} {thresh:.2f}  (farmer input: {val:.2f})")
        return steps

    def recommend(
        self,
        *,
        N: float,
        P: float,
        K: float,
        ph: float,
        temperature_c: float,
        rainfall_mm: float,
        humidity_pct: float,
    ) -> dict[str, Any]:
        x_vec = np.array([[N, P, K, ph, temperature_c, rainfall_mm, humidity_pct]], dtype=float)
        dt_pred = str(self.dt_model.predict(x_vec)[0])
        knn_pred = str(self.knn_model.predict(x_vec)[0])
        knn_probs = self.knn_model.predict_proba(x_vec)[0]
        classes = list(self.knn_model.classes_)

        ranked = sorted(
            [
                {
                    "crop": str(c),
                    "confidence": round(float(p), 3),
                    "agro_ecological_zone": self.zone_by_crop.get(str(c), ""),
                }
                for c, p in zip(classes, knn_probs)
            ],
            key=lambda item: item["confidence"],
            reverse=True,
        )[:3]

        rule_path = self._extract_decision_path(x_vec)
        return {
            "recommended_crop": dt_pred,
            "agro_ecological_zone": self.zone_by_crop.get(dt_pred, ""),
            "knn_cross_check_crop": knn_pred,
            "models_agree": dt_pred == knn_pred,
            "top_3_candidates": ranked,
            "decision_tree_rule_path": rule_path,
            "model_benchmarks": {
                "training_samples": self.sample_count,
                "decision_tree_5fold_cv": round(self.dt_cv_accuracy * 100, 2),
                "knn_5fold_cv": round(self.knn_cv_accuracy * 100, 2),
                "feature_importances": self.feature_importances,
            },
        }
