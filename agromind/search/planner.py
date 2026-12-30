"""State-Space A* Search Planner: Minimum-Cost Farm Recovery Action Sequence Under Budget."""

from __future__ import annotations

import heapq
from dataclasses import dataclass
from typing import Any

# State tuple: (pest_free, fungus_free, moisture_ok, nutrients_ok, weeds_clear)
FieldState = tuple[bool, bool, bool, bool, bool]
GOAL_STATE: FieldState = (True, True, True, True, True)


@dataclass(frozen=True)
class FarmAction:
    name: str
    cost_fcfa: int
    organic: bool
    fixes: tuple[int, ...]  # indices in FieldState turned to True
    description: str


FARM_ACTIONS: tuple[FarmAction, ...] = (
    FarmAction("Neem Bio-Spray", 3500, True, (0,), "Organic neem seed oil extract controls caterpillars & sucking pests."),
    FarmAction("Targeted Insecticide Spray", 5500, False, (0,), "Rapid knockdown of severe Fall Armyworm / Capsid pest outbreak."),
    FarmAction("Sanitary Pruning & Mulching", 2500, True, (1, 4), "Removes blighted foliage, improves airflow, and suppresses weeds."),
    FarmAction("Copper Fungicide Spray", 6500, False, (1,), "Curative/preventive copper spray for Black Pod & Late Blight."),
    FarmAction("Morning Irrigation + Grass Mulch", 2500, True, (2,), "Restores root-zone soil moisture and cuts evaporation."),
    FarmAction("Compost & Poultry Manure Side-Dress", 4500, True, (3,), "Slow-release organic nitrogen, phosphorus & soil humus."),
    FarmAction("NPK 20-10-10 Mineral Side-Dress", 6000, False, (3,), "Fast-acting mineral NPK booster for nutrient-deficient crops."),
    FarmAction("Manual Weeding & Soil Ridging", 2000, True, (4,), "Clears competing weeds and improves water drainage."),
    FarmAction("Integrated Organic Bundle (Mulch + Compost + Neem)", 9500, True, (0, 2, 3), "Combined organic intervention fixing pests, moisture & nutrients together."),
)


def _admissible_heuristic(state: FieldState, organic_only: bool) -> float:
    """Admissible heuristic h(s): lower bound on FCFA needed to resolve remaining field problems."""
    remaining = sum(1 for ok in state if not ok)
    if remaining == 0:
        return 0.0
    # Cheapest per-problem marginal cost among available actions (2500 / 2 = 1250 FCFA per problem)
    return remaining * 1250.0


def plan_crop_recovery(
    *,
    has_pests: bool = False,
    has_fungus: bool = False,
    is_dry: bool = False,
    low_nutrients: bool = False,
    has_weeds: bool = False,
    budget_fcfa: int = 25000,
    organic_only: bool = False,
) -> dict[str, Any]:
    """Run State-Space A* Search to find the cheapest valid sequence of farming actions."""
    start: FieldState = (
        not has_pests,
        not has_fungus,
        not is_dry,
        not low_nutrients,
        not has_weeds,
    )
    allowed_actions = [a for a in FARM_ACTIONS if (not organic_only or a.organic)]

    pq: list[tuple[float, int, FieldState, list[FarmAction]]] = [
        (_admissible_heuristic(start, organic_only), 0, start, [])
    ]
    best_cost: dict[FieldState, int] = {start: 0}
    nodes_expanded = 0

    while pq:
        _, g_cost, state, plan = heapq.heappop(pq)
        if g_cost > best_cost.get(state, 10**9):
            continue
        nodes_expanded += 1
        if state == GOAL_STATE:
            return {
                "algorithm": "State-Space A*",
                "feasible_within_budget": g_cost <= budget_fcfa,
                "total_cost_fcfa": g_cost,
                "budget_fcfa": budget_fcfa,
                "remaining_budget_fcfa": budget_fcfa - g_cost,
                "organic_only": organic_only,
                "nodes_expanded": nodes_expanded,
                "steps": [
                    {
                        "step": idx,
                        "action": a.name,
                        "cost_fcfa": a.cost_fcfa,
                        "organic": a.organic,
                        "description": a.description,
                    }
                    for idx, a in enumerate(plan, start=1)
                ],
                "explanation": (
                    f"State-Space A* evaluated {nodes_expanded} field states and found the minimum-cost "
                    f"recovery plan ({g_cost:,} FCFA across {len(plan)} action(s))."
                ),
            }

        for act in allowed_actions:
            # Only apply actions that actually fix at least one unresolved problem
            if not any(not state[idx] for idx in act.fixes):
                continue
            nxt_list = list(state)
            for idx in act.fixes:
                nxt_list[idx] = True
            nxt_state: FieldState = (nxt_list[0], nxt_list[1], nxt_list[2], nxt_list[3], nxt_list[4])
            nxt_g = g_cost + act.cost_fcfa
            if nxt_g < best_cost.get(nxt_state, 10**9):
                best_cost[nxt_state] = nxt_g
                f_val = nxt_g + _admissible_heuristic(nxt_state, organic_only)
                heapq.heappush(pq, (f_val, nxt_g, nxt_state, [*plan, act]))

    return {
        "algorithm": "State-Space A*",
        "feasible_within_budget": False,
        "total_cost_fcfa": 0,
        "budget_fcfa": budget_fcfa,
        "remaining_budget_fcfa": budget_fcfa,
        "organic_only": organic_only,
        "nodes_expanded": nodes_expanded,
        "steps": [],
        "explanation": "No recovery plan found.",
    }
