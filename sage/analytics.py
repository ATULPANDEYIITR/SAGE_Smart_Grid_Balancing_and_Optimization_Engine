"""Bounded what-if sensitivity analysis over the single-hour dispatch engine."""
from __future__ import annotations

from typing import Any

from .models import GridScenario, ValidationError, finite_number
from .optimizer import optimize_dispatch

MAX_SENSITIVITY_POINTS = 25
SUPPORTED_PARAMETERS = {"demand_mw", "renewable_mw"}


def analyze_sensitivity(
    scenario: GridScenario,
    parameter: object,
    start: object,
    stop: object,
    points: object = 9,
) -> dict[str, Any]:
    """Sweep one bounded MW input while holding the other at its scenario value."""
    if not isinstance(parameter, str) or parameter not in SUPPORTED_PARAMETERS:
        raise ValidationError(
            "parameter must be either 'demand_mw' or 'renewable_mw'"
        )
    if isinstance(points, bool) or not isinstance(points, int):
        raise ValidationError("points must be an integer")
    if not 2 <= points <= MAX_SENSITIVITY_POINTS:
        raise ValidationError(
            f"points must be between 2 and {MAX_SENSITIVITY_POINTS}"
        )

    minimum = 1.0 if parameter == "demand_mw" else 0.0
    start_value = finite_number(
        start, "start", minimum=minimum, maximum=100_000.0
    )
    stop_value = finite_number(
        stop, "stop", minimum=minimum, maximum=100_000.0
    )
    if stop_value < start_value:
        raise ValidationError("stop must be greater than or equal to start")

    rows: list[dict[str, Any]] = []
    for index in range(points):
        value = (
            start_value
            + (stop_value - start_value) * index / (points - 1)
        )
        if parameter == "demand_mw":
            dispatch = optimize_dispatch(
                scenario, demand_mw=value, renewable_mw=None
            )
        else:
            dispatch = optimize_dispatch(
                scenario, demand_mw=None, renewable_mw=value
            )

        metrics = dispatch["metrics"]
        battery = dispatch["battery"]
        renewable = dispatch["renewable"]
        rows.append(
            {
                "index": index,
                "parameter_value_mw": round(value, 2),
                "status": dispatch["status"],
                "served_load_mw": dispatch["served_load_mw"],
                "unserved_load_mw": dispatch["unserved_load_mw"],
                "reserve_margin_pct": metrics["reserve_margin_pct"],
                "renewable_share_pct": metrics["renewable_share_pct"],
                "operating_cost_per_hour": metrics["operating_cost_per_hour"],
                "estimated_emissions_tonnes_per_hour": metrics[
                    "estimated_emissions_tonnes_per_hour"
                ],
                "curtailed_mw": renewable["curtailed_mw"],
                "battery_mode": battery["mode"],
                "battery_soc_pct": battery["soc_pct"],
            }
        )

    reserve_values = [float(row["reserve_margin_pct"]) for row in rows]
    unserved_values = [float(row["unserved_load_mw"]) for row in rows]
    cost_values = [float(row["operating_cost_per_hour"]) for row in rows]
    emissions_values = [
        float(row["estimated_emissions_tonnes_per_hour"]) for row in rows
    ]
    return {
        "scenario": {
            "key": scenario.key,
            "name": scenario.name,
        },
        "parameter": parameter,
        "units": "MW",
        "point_count": len(rows),
        "fixed_input": {
            "demand_mw": scenario.demand_mw
            if parameter == "renewable_mw"
            else None,
            "renewable_mw": scenario.renewable_mw
            if parameter == "demand_mw"
            else None,
        },
        "rows": rows,
        "summary": {
            "minimum_reserve_margin_pct": round(min(reserve_values), 2),
            "maximum_unserved_load_mw": round(max(unserved_values), 2),
            "minimum_operating_cost_per_hour": round(min(cost_values), 2),
            "maximum_operating_cost_per_hour": round(max(cost_values), 2),
            "minimum_emissions_tonnes_per_hour": round(min(emissions_values), 3),
            "maximum_emissions_tonnes_per_hour": round(max(emissions_values), 3),
            "critical_points": sum(row["status"] == "critical" for row in rows),
            "constrained_points": sum(
                row["status"] == "constrained" for row in rows
            ),
        },
        "assumptions": [
            "Each point is an independent one-hour dispatch from the selected scenario's initial battery state.",
            "The non-swept input remains at the selected scenario default.",
            "Scenario values and outputs are illustrative and are not live grid telemetry.",
        ],
    }
