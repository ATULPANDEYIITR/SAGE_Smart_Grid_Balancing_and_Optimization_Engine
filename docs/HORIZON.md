# Chronological horizon planning

## Purpose

The horizon planner extends the single-hour dispatch engine into a sequence of hourly operating intervals. It is intended for deterministic scenario analysis and educational planning. It is not an autonomous dispatch controller and does not consume live grid telemetry.

## Model behavior

For each interval, SAGE calls the existing dispatch optimizer with the demand and renewable availability supplied for that hour. The battery state of charge produced by one interval becomes the initial state of charge for the next interval. Generator dispatch remains renewable-first, storage-constrained and merit-order based.

The planner does not solve a global mathematical-programming optimum across the entire horizon. It applies the existing deterministic single-interval policy sequentially. It therefore provides chronological state continuity, not a commitment or unit-dispatch solution with look-ahead, ramp constraints or inter-temporal cost optimization.

Every interval is one hour:
- MW is interval average power.
- MWh is energy over the one-hour interval.
- Cost is summed as illustrative currency units for the horizon.
- Emissions are summed as estimated metric tonnes for the horizon.

The planner accepts from 1 to 168 hourly intervals. Each interval must contain exactly two fields: **demand_mw** and **renewable_mw**. Demand must be finite and from 1 to 100,000 MW. Renewable availability must be finite and from 0 to 100,000 MW. Booleans, strings, missing fields, extra fields and non-finite values are rejected.

## HTTP contract

**POST /api/horizon**

Headers:
- Content-Type: application/json

Request:
~~~json
{
  "scenario": "balanced",
  "intervals": [
    {"demand_mw": 2500, "renewable_mw": 3000},
    {"demand_mw": 5800, "renewable_mw": 1450}
  ]
}
~~~

**scenario** is optional and defaults to balanced. Supported scenarios are balanced, peak and surplus.

The response includes:
- **scenario**: the selected baseline scenario.
- **plan.interval_count**: number of hourly intervals.
- **plan.status**: balanced, constrained or critical.
- **plan.intervals**: per-hour dispatch, SOC before and after, reserve, shortage and cost/emissions estimates.
- **plan.summary**: cumulative energy, battery, cost and emissions figures.
- **plan.warnings**: interval-level reliability warnings aggregated for the horizon.

A critical horizon contains at least one interval with modeled unserved demand. A constrained horizon contains no shortage but at least one interval below the 10% advisory reserve threshold. These labels are simulation signals only.

## Aggregation and interpretation

Demand, served load, unserved load, renewable-to-load energy, renewable-to-storage energy, curtailed renewable energy, battery charge/discharge energy and firm generation are accumulated as MWh. Operating cost and estimated emissions are summed across the hourly intervals. **minimum_reserve_margin_pct** is the lowest interval reserve margin.

The battery SOC summary reports the initial and ending state. Each interval also reports its SOC before and after dispatch. The planner does not carry state between separate API requests; each request starts from the selected scenario's configured initial SOC.

## Limits

- No transmission network, voltage, frequency, reactive power or contingency constraints.
- No generator startup, shutdown, minimum up/down, ramp-rate or fuel constraints.
- No probabilistic renewable or demand forecast.
- No market bidding, settlement or tariff model.
- No authentication, persistence, tenancy or production deployment support.
- No live OT, SCADA or EMS connectivity.

Do not use the results as operating instructions or as the sole basis for grid reliability, safety or investment decisions.
