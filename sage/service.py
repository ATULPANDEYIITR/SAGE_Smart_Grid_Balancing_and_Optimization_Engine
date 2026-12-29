"""Application services used by the HTTP API."""
from __future__ import annotations

import math

from .analytics import analyze_sensitivity
from .comparison import compare_scenarios
from .horizon import optimize_horizon
from .optimizer import optimize_dispatch
from .scenarios import get_scenario, scenario_catalog


def run_dispatch(scenario_key="balanced", demand_mw=None, renewable_mw=None):
    scenario = get_scenario(scenario_key)
    return {
        "scenario": {
            "key": scenario.key,
            "name": scenario.name,
            "description": scenario.description,
        },
        "dispatch": optimize_dispatch(scenario, demand_mw, renewable_mw),
    }


def run_horizon(scenario_key="balanced", intervals=None):
    scenario = get_scenario(scenario_key)
    return {
        "scenario": {
            "key": scenario.key,
            "name": scenario.name,
            "description": scenario.description,
        },
        "plan": optimize_horizon(scenario, intervals),
    }


def run_scenario_comparison(scenario_keys):
    """Compare selected built-in scenarios using their configured defaults."""
    return compare_scenarios(scenario_keys)


def run_sensitivity(scenario_key="balanced", parameter=None, start=None, stop=None, points=9):
    """Evaluate a bounded one-parameter sweep using the existing dispatch engine."""
    scenario = get_scenario(scenario_key)
    return analyze_sensitivity(scenario, parameter, start, stop, points)


def _forecast_inputs(scenario):
    rows = []
    for hour in range(24):
        daylight = max(0.0, math.sin(math.pi * (hour - 6) / 12))
        demand_factor = (
            0.82
            + 0.13 * math.cos((hour - 19) * math.pi / 12)
            + 0.07 * math.cos((hour - 8) * math.pi / 12)
        )
        wind_factor = 0.78 + 0.16 * math.sin((hour + 2) * math.pi / 8)
        renewable = (
            scenario.solar_mw * daylight
            + scenario.wind_mw * max(0.35, wind_factor)
        )
        demand = scenario.demand_mw * max(0.68, demand_factor)
        rows.append(
            {
                "hour": f"{hour:02d}:00",
                "demand_mw": round(demand, 2),
                "renewable_mw": round(renewable, 2),
            }
        )
    return rows


def _forecast_data(key):
    scenario = get_scenario(key)
    inputs = _forecast_inputs(scenario)
    plan = optimize_horizon(
        scenario,
        [
            {
                "demand_mw": row["demand_mw"],
                "renewable_mw": row["renewable_mw"],
            }
            for row in inputs
        ],
    )
    rows = []
    for source, result in zip(inputs, plan["intervals"]):
        rows.append(
            {
                "hour": source["hour"],
                "demand_mw": result["demand_mw"],
                "renewable_mw": result["renewable_available_mw"],
                "reserve_margin_pct": result["reserve_margin_pct"],
                "status": result["status"],
                "battery_soc_before_mwh": result["battery_soc_before_mwh"],
                "battery_soc_mwh": result["battery_soc_mwh"],
                "battery_soc_pct": result["battery_soc_pct"],
                "battery_mode": result["battery_mode"],
                "unserved_load_mw": result["unserved_load_mw"],
            }
        )
    return rows, plan["summary"]


def _forecast(key):
    return _forecast_data(key)[0]


def dashboard_data(key="balanced"):
    result = run_dispatch(key)
    forecast, forecast_summary = _forecast_data(key)
    return {
        **result,
        "forecast": forecast,
        "forecast_summary": forecast_summary,
        "scenario_catalog": scenario_catalog(),
        "meta": {
            "product": "SAGE Grid Intelligence",
            "mode": "SIMULATION",
            "interval": "1-hour dispatch",
            "version": "1.3.0",
            "disclaimer": (
                "Illustrative simulation only. Not connected to live grid assets "
                "or control systems."
            ),
        },
    }
