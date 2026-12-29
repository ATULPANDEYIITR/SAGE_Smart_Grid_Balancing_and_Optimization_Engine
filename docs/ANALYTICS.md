# Dispatch sensitivity analysis

## Purpose

The Sensitivity Lab runs a bounded one-parameter sweep through the existing single-hour dispatch optimizer. It helps compare how demand or renewable availability changes affect reserve, shortage, renewable share, operating cost and modeled emissions.

Every sweep point is an independent one-hour simulation. The selected scenario's initial battery state is reset for each point; this endpoint does not carry battery state between rows. Use POST /api/horizon when chronological state continuity is required.

## HTTP contract

**POST /api/sensitivity**

Headers:
- Content-Type: application/json

Example demand sweep:

~~~json
{
  "scenario": "balanced",
  "parameter": "demand_mw",
  "start": 3000,
  "stop": 6000,
  "points": 7
}
~~~

Example renewable availability sweep:

~~~json
{
  "scenario": "peak",
  "parameter": "renewable_mw",
  "start": 0,
  "stop": 3500,
  "points": 8
}
~~~

Fields:
- **scenario**: optional scenario key; defaults to balanced.
- **parameter**: required; demand_mw or renewable_mw.
- **start / stop**: required finite MW boundaries. Demand is 1–100,000 MW; renewable availability is 0–100,000 MW. Stop must not be lower than start.
- **points**: optional integer from 2 to 25; defaults to 9.

The non-swept input remains at the scenario's configured default. Unknown properties, booleans in numeric fields, non-finite values, unsupported parameters, invalid bounds and excessive point counts are rejected.

## Results

Each row reports its MW input, status, served/unserved load, reserve margin, renewable share, estimated operating cost, estimated emissions, renewable curtailment and battery state. The summary reports the minimum reserve margin, maximum shortage, ranges of cost and emissions, and numbers of critical/constrained points.

A critical point contains modeled unserved demand. A constrained point has no shortage but falls below the 10% advisory reserve threshold. The threshold is a simulation indicator, not a grid-code compliance test.

## Limitations

- The sweep is one-dimensional; it does not solve a multidimensional optimization problem.
- Every point is independent and starts from the scenario's initial battery state.
- It does not include transmission constraints, generator commitment, ramping, fuel limits, uncertainty, market settlement or probabilistic forecasts.
- Cost and emissions are illustrative estimates derived from the selected scenario.
- It is not live telemetry, an operational recommendation or a control interface.

Use the results for exploratory software/model analysis only, not as the sole basis for real-world operating or investment decisions.
