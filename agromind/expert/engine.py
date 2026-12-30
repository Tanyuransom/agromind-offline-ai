"""White-Box Forward-Chaining Rule Engine with Certainty Factors & Step-by-Step Reasoning Traces."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DEFAULT_RULES_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "disease_rules.json"


class AgroExpertSystem:
    """Explainable IF-THEN Forward-Chaining Diagnostic Expert System for Cameroonian Crops."""

    def __init__(self, rules_path: Path | None = None) -> None:
        self.path = rules_path or DEFAULT_RULES_PATH
        raw = json.loads(self.path.read_text(encoding="utf-8"))
        self.metadata: dict[str, Any] = raw["metadata"]
        self.rules: list[dict[str, Any]] = raw["rules"]

    def catalog(self) -> dict[str, Any]:
        crops = sorted({r["crop"] for r in self.rules if r["crop"] != "any"})
        symptoms = sorted(
            {
                s
                for r in self.rules
                for s in (*r["required_symptoms"], *r["supporting_symptoms"])
            }
        )
        return {
            "rule_count": len(self.rules),
            "crops": crops,
            "symptoms": symptoms,
        }

    def diagnose(self, crop: str, observed_symptoms: list[str]) -> dict[str, Any]:
        crop_low = crop.strip().lower()
        obs_set = {s.strip().lower() for s in observed_symptoms if s.strip()}
        matches: list[dict[str, Any]] = []
        trace: list[str] = [
            f"Working Memory initialized: crop='{crop_low}', observed_symptoms={sorted(obs_set)}"
        ]

        for rule in self.rules:
            if rule["crop"] != "any" and rule["crop"] != crop_low:
                continue

            req = set(rule["required_symptoms"])
            sup = set(rule["supporting_symptoms"])
            matched_req = sorted(req & obs_set)
            missing_req = sorted(req - obs_set)
            matched_sup = sorted(sup & obs_set)

            if not matched_req and not matched_sup:
                continue

            req_ratio = len(matched_req) / max(len(req), 1)
            sup_ratio = len(matched_sup) / max(len(sup), 1)
            # Forward-chaining Certainty Factor (CF): full fire when all required antecedents hold
            if not missing_req:
                status = "FIRED_EXACT"
                cf = min(0.99, round(rule["base_cf"] * (0.88 + 0.12 * sup_ratio), 3))
            else:
                status = "PARTIAL_MATCH"
                cf = round(rule["base_cf"] * (0.55 * req_ratio + 0.25 * sup_ratio), 3)

            if cf < 0.25:
                continue

            rule_trace = (
                f"[{status}] Rule {rule['rule_id']} ({rule['diagnosis']}): "
                f"matched {len(matched_req)}/{len(req)} required {matched_req}, "
                f"{len(matched_sup)}/{len(sup)} supporting {matched_sup} -> CF={cf:.2f}"
            )
            trace.append(rule_trace)
            matches.append(
                {
                    "rule_id": rule["rule_id"],
                    "diagnosis": rule["diagnosis"],
                    "category": rule["category"],
                    "severity": rule["severity"],
                    "match_status": status,
                    "certainty_factor": cf,
                    "matched_required": matched_req,
                    "missing_required": missing_req,
                    "matched_supporting": matched_sup,
                    "organic_remedy": rule["organic_remedy"],
                    "chemical_remedy": rule["chemical_remedy"],
                    "prevention": rule["prevention"],
                    "estimated_cost_fcfa": rule["estimated_cost_fcfa"],
                }
            )

        matches.sort(key=lambda m: (m["match_status"] == "FIRED_EXACT", m["certainty_factor"]), reverse=True)
        if not matches:
            trace.append("No diagnostic rule met threshold CF >= 0.25; recommend field inspection by agricultural extension officer.")

        return {
            "crop": crop_low,
            "observed_symptoms": sorted(obs_set),
            "diagnosis_count": len(matches),
            "top_diagnosis": matches[0] if matches else None,
            "all_matches": matches,
            "reasoning_trace": trace,
        }
