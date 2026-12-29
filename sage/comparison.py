"""Side-by-side comparison of the built-in illustrative dispatch scenarios."""
from __future__ import annotations

from typing import Any

from .models import ValidationError
from .optimizer import optimize_dispatch
from .scenarios import get_scenario

MIN_COMPARISON_SCENARIOS = 2
MAX_COMPARISON_SCENARIOS = 3


def compare_scenarios(scenario_keys: object) -> dict[str, Any]:
    """Evaluate two or three distinct scenarios using their configured defaults.

    Each row is an independent one-hour dispatch. Results are deliberately
    reported as separate metrics; no arbitrary composite score is calculated.
    """
    if not isinstance(scenario_keys, list):
        raise ValidationError("scenario_keys must be an array")
    if not MIN_COMPARISON_SCENARIOS <= len(scenario_keys) <= MAX_COMPARISON_SCENARIOS:
        raise ValidationError(
            f"scenario_keys must contain {MIN_COMPARISON_SCENARIOS} to "
            f"{MAX_COMPARISON_SCENARIOS} scenarios"
        )
    if any(not isinstance(key, str) for key in scenario_keys):
        raise ValidationError("each scenario key must be a string")
    if len(set(scenario_keys)) != len(scenario_keys):
        raise ValidationError("scenario_keys must not contain duplicates")

    rows: list[dict[str, Any]] = []
    for key in scenario_keys:
        scenario = get_scenario(key)
        result = optimize_dispatch(scenario)
        metrics = result["metrics"]
        generation: dict[str, float] = {}
        for unit in result["generators"]:
            technology = unit["technology"]
            generation[technology] = round(
                generation.get(technology, 0.0) + float(unit["dispatched_mw"]), 2
            )
        rows.append(
            {
                "scenario": {
                    "key": scenario.key,
                    "name": scenario.name,
                    "description": scenario.description,
                },
                "status": result["status"],
                "demand_mw": result["demand_mw"],
                "renewable_available_mw": result["renewable"]["available_mw"],
                "served_load_mw": result["served_load_mw"],
                "unserved_load_mw": result["unserved_load_mw"],
                "renewable_share_pct": metrics["renewable_share_pct"],
                "reserve_margin_pct": metrics["reserve_margin_pct"],
                "operating_cost_per_hour": metrics["operating_cost_per_hour"],
                "estimated_emissions_tonnes_per_hour": metrics[
                    "estimated_emissions_tonnes_per_hour"
                ],
                "curtailed_mw": result["renewable"]["curtailed_mw"],
                "battery_mode": result["battery"]["mode"],
                "battery_soc_pct": result["battery"]["soc_pct"],
                "generation_by_technology": generation,
            }
        )

    def lowest(field: str) -> dict[str, str]:
        selected = min(rows, key=lambda row: float(row[field]))
        return {
            "scenario_key": selected["scenario"]["key"],
            "scenario_name": selected["scenario"]["name"],
        }

    def highest(field: str) -> dict[str, str]:
        selected = max(rows, key=lambda row: float(row[field]))
        return {
            "scenario_key": selected["scenario"]["key"],
            "scenario_name": selected["scenario"]["name"],
        }

    return {
        "comparison_count": len(rows),
        "method": "independent_one_hour_dispatch",
        "rows": rows,
        "extremes": {
            "lowest_modeled_cost": lowest("operating_cost_per_hour"),
            "lowest_modeled_emissions": lowest(
                "estimated_emissions_tonnes_per_hour"
            ),
            "highest_renewable_share": highest("renewable_share_pct"),
            "highest_reserve_margin": highest("reserve_margin_pct"),
        },
        "assumptions": [
            "Each scenario is evaluated independently using its configured default inputs.",
            "Each run starts from that scenario's configured initial battery state of charge.",
            "Cost and emissions are illustrative model estimates, not market settlements or measured emissions.",
            "No composite ranking or operational recommendation is calculated.",
        ],
    }
