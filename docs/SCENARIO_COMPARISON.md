# Scenario comparison

## Purpose

Scenario comparison evaluates two or three built-in SAGE operating scenarios side by side using the existing one-hour dispatch optimizer. It makes trade-offs visible without changing dispatch rules or inventing a composite quality score.

## API

**POST /api/compare**

~~~json
{
  "scenario_keys": ["balanced", "peak", "surplus"]
}
~~~

The request must contain exactly one property, `scenario_keys`. It must be an array of 2 or 3 distinct string keys chosen from:

- `balanced`
- `peak`
- `surplus`

The server rejects unsupported keys, duplicate keys, non-string values, unknown properties and lists outside the supported length.

## Results

Each row reports scenario identity, operating status, configured demand and renewable availability, served and unserved load, renewable share, reserve margin, modeled operating cost, estimated emissions, renewable curtailment, battery mode and state of charge, and dispatched generation by technology.

The `extremes` object identifies the lowest modeled cost, lowest modeled emissions, highest renewable share and highest reserve margin among the selected rows. These are independent comparisons of different metrics. They are not a combined ranking, and the lowest-cost or lowest-emissions scenario is not necessarily the most reliable.

## Assumptions and limitations

- Each scenario is an independent one-hour dispatch using its configured defaults.
- Battery state is reset to the selected scenario's configured starting SOC for each comparison.
- The endpoint does not apply user-specific demand/renewable overrides.
- Costs and emissions are illustrative model estimates.
- Transmission, contingency, voltage, frequency, unit commitment, ramping and uncertainty are not modeled.
- No scenario is declared operationally optimal or recommended.

Use the comparison for exploratory simulation and model education only. It is not a live grid status tool or an operating recommendation.

## Browser workflow

Open the **Scenario compare** workspace from the dashboard navigation. Select two or three scenarios and choose **Compare selected scenarios**. The page displays four separate metric extremes, relative comparison bars and a detailed dispatch table. Export the most recent comparison to CSV.

Recent comparisons are stored in browser `sessionStorage` for the current tab session only. Select a history item to rerun the same scenario set against the current application code. Clear the history to remove these tab-local snapshots. The server does not persist comparison history.
