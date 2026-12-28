"""Chronological multi-interval dispatch planning.

The planner reuses the single-interval optimizer while carrying battery state
of charge forward between intervals. Each interval is one hour.
"""
from __future__ import annotations

from typing import Any

from .models import GridScenario, ValidationError, finite_number
from .optimizer import optimize_dispatch

MAX_HORIZON_INTERVALS = 168


def optimize_horizon(
    scenario: GridScenario,
    intervals: object,
) -> dict[str, Any]:
    """Optimize a bounded sequence of hourly demand and renewable inputs.

    The input is deliberately stateless: callers provide a scenario and a list
    of hourly operating points. The returned plan contains the resulting
    battery trajectory and aggregate energy, cost, emissions and reliability
    indicators.
    """
    if not isinstance(intervals, list):
        raise ValidationError("intervals must be an array")
    if not 1 <= len(intervals) <= MAX_HORIZON_INTERVALS:
        raise ValidationError(
            f"intervals must contain between 1 and {MAX_HORIZON_INTERVALS} hourly points"
        )

    initial_soc = scenario.battery_soc_mwh
    current_soc = initial_soc
    rows: list[dict[str, Any]] = []
    totals = {
        "demand_energy_mwh": 0.0,
        "served_energy_mwh": 0.0,
        "unserved_energy_mwh": 0.0,
        "renewable_to_load_mwh": 0.0,
        "renewable_to_storage_mwh": 0.0,
        "renewable_curtailed_mwh": 0.0,
        "battery_charge_energy_mwh": 0.0,
        "battery_discharge_energy_mwh": 0.0,
        "firm_generation_energy_mwh": 0.0,
        "operating_cost": 0.0,
        "estimated_emissions_tonnes": 0.0,
    }
    reserve_margins: list[float] = []
    critical_intervals = 0
    constrained_intervals = 0

    for index, point in enumerate(intervals):
        prefix = f"intervals[{index}]"
        if not isinstance(point, dict):
            raise ValidationError(f"{prefix} must be an object")
        unexpected = set(point) - {"demand_mw", "renewable_mw"}
        missing = {"demand_mw", "renewable_mw"} - set(point)
        if unexpected:
            raise ValidationError(
                f"{prefix} contains unsupported field(s): {', '.join(sorted(unexpected))}"
            )
        if missing:
            raise ValidationError(
                f"{prefix} is missing required field(s): {', '.join(sorted(missing))}"
            )

        demand = finite_number(
            point["demand_mw"], f"{prefix}.demand_mw", minimum=1, maximum=100_000
        )
        renewable = finite_number(
            point["renewable_mw"], f"{prefix}.renewable_mw", maximum=100_000
        )

        # Replacing only SOC preserves every other validated scenario parameter.
        interval_scenario = scenario.__class__(
            key=scenario.key,
            name=scenario.name,
            description=scenario.description,
            demand_mw=scenario.demand_mw,
            renewable_mw=scenario.renewable_mw,
            solar_mw=scenario.solar_mw,
            wind_mw=scenario.wind_mw,
            battery_capacity_mwh=scenario.battery_capacity_mwh,
            battery_soc_mwh=current_soc,
            battery_min_soc_mwh=scenario.battery_min_soc_mwh,
            battery_max_charge_mw=scenario.battery_max_charge_mw,
            battery_max_discharge_mw=scenario.battery_max_discharge_mw,
            battery_round_trip_efficiency=scenario.battery_round_trip_efficiency,
            generators=scenario.generators,
        )
        dispatch = optimize_dispatch(interval_scenario, demand, renewable)
        battery = dispatch["battery"]
        renewable_data = dispatch["renewable"]
        metrics = dispatch["metrics"]
        generator_energy = sum(float(row["dispatched_mw"]) for row in dispatch["generators"])
        soc_before = current_soc
        current_soc = float(battery["soc_after_mwh"])
        reserve_margin = float(metrics["reserve_margin_pct"])
        status = str(dispatch["status"])

        totals["demand_energy_mwh"] += demand
        totals["served_energy_mwh"] += float(dispatch["served_load_mw"])
        totals["unserved_energy_mwh"] += float(dispatch["unserved_load_mw"])
        totals["renewable_to_load_mwh"] += float(renewable_data["to_load_mw"])
        totals["renewable_to_storage_mwh"] += float(renewable_data["to_storage_mw"])
        totals["renewable_curtailed_mwh"] += float(renewable_data["curtailed_mw"])
        totals["battery_charge_energy_mwh"] += float(battery["charge_mw"])
        totals["battery_discharge_energy_mwh"] += float(battery["discharge_mw"])
        totals["firm_generation_energy_mwh"] += generator_energy
        totals["operating_cost"] += float(metrics["operating_cost_per_hour"])
        totals["estimated_emissions_tonnes"] += float(
            metrics["estimated_emissions_tonnes_per_hour"]
        )
        reserve_margins.append(reserve_margin)
        critical_intervals += status == "critical"
        constrained_intervals += status == "constrained"

        rows.append(
            {
                "index": index,
                "demand_mw": round(demand, 2),
                "renewable_available_mw": round(renewable, 2),
                "served_load_mw": dispatch["served_load_mw"],
                "unserved_load_mw": dispatch["unserved_load_mw"],
                "renewable_to_load_mw": renewable_data["to_load_mw"],
                "renewable_to_storage_mw": renewable_data["to_storage_mw"],
                "renewable_curtailed_mw": renewable_data["curtailed_mw"],
                "battery_mode": battery["mode"],
                "battery_charge_mw": battery["charge_mw"],
                "battery_discharge_mw": battery["discharge_mw"],
                "battery_soc_before_mwh": round(soc_before, 2),
                "battery_soc_mwh": battery["soc_after_mwh"],
                "battery_soc_pct": battery["soc_pct"],
                "firm_generation_mw": round(generator_energy, 2),
                "reserve_margin_pct": reserve_margin,
                "operating_cost_per_hour": metrics["operating_cost_per_hour"],
                "estimated_emissions_tonnes_per_hour": metrics[
                    "estimated_emissions_tonnes_per_hour"
                ],
                "status": status,
                "dispatch": dispatch,
            }
        )

    served = totals["served_energy_mwh"]
    renewable_share = (
        totals["renewable_to_load_mwh"] / served * 100.0 if served > 0 else 0.0
    )
    unserved = totals["unserved_energy_mwh"]
    status = (
        "critical"
        if critical_intervals
        else "constrained"
        if constrained_intervals
        else "balanced"
    )
    warnings: list[str] = []
    if critical_intervals:
        warnings.append(
            f"{critical_intervals} interval(s) contain modeled unserved demand."
        )
    if constrained_intervals:
        warnings.append(
            f"{constrained_intervals} interval(s) fall below the 10% advisory reserve threshold."
        )

    summary = {
        "demand_energy_mwh": round(totals["demand_energy_mwh"], 2),
        "served_energy_mwh": round(served, 2),
        "unserved_energy_mwh": round(unserved, 2),
        "renewable_to_load_mwh": round(totals["renewable_to_load_mwh"], 2),
        "renewable_to_storage_mwh": round(totals["renewable_to_storage_mwh"], 2),
        "renewable_curtailed_mwh": round(totals["renewable_curtailed_mwh"], 2),
        "battery_charge_energy_mwh": round(totals["battery_charge_energy_mwh"], 2),
        "battery_discharge_energy_mwh": round(totals["battery_discharge_energy_mwh"], 2),
        "firm_generation_energy_mwh": round(totals["firm_generation_energy_mwh"], 2),
        "renewable_share_pct": round(renewable_share, 2),
        "operating_cost": round(totals["operating_cost"], 2),
        "estimated_emissions_tonnes": round(totals["estimated_emissions_tonnes"], 3),
        "minimum_reserve_margin_pct": round(min(reserve_margins), 2),
        "initial_battery_soc_mwh": round(initial_soc, 2),
        "ending_battery_soc_mwh": round(current_soc, 2),
        "ending_battery_soc_pct": round(
            current_soc / scenario.battery_capacity_mwh * 100.0
            if scenario.battery_capacity_mwh
            else 0.0,
            2,
        ),
        "critical_intervals": critical_intervals,
        "constrained_intervals": constrained_intervals,
    }
    return {
        "interval_hours": 1,
        "interval_count": len(rows),
        "status": status,
        "intervals": rows,
        "summary": summary,
        "warnings": warnings,
    }
