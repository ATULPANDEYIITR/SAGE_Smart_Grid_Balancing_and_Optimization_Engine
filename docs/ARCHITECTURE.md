# Architecture

SAGE has two execution surfaces over a shared, documented dispatch policy.

- Python standard-library HTTP service serves the dashboard and JSON API.
- C++17 library and CLI provide a native implementation and build-time validation.
- Static browser assets use same-origin requests; no external runtime services are needed.
- A process-local observability registry tracks aggregate HTTP activity without retaining request payloads.

## Python request path

1. main.py reads bind configuration from command-line arguments and process environment.
2. sage.server routes requests, validates size and shape, and serves static files beneath web/.
3. sage.server assigns a per-request correlation ID and records request timing/status through sage.observability.
4. sage.service selects scenarios, builds the deterministic 24-point profile, coordinates dispatch and invokes bounded sensitivity analysis.
5. sage.models validates domain values and units.
6. sage.optimizer calculates one-hour renewable, battery and merit-order allocations plus reliability and cost indicators.
7. sage.horizon applies that optimizer sequentially over an hourly profile and carries battery state of charge forward.

## Dispatch policy

Each interval represents one hour. Renewable generation supplies demand first. Excess renewable power charges storage within charge-power and capacity limits. Storage discharges against net load above 72% of firm nameplate capacity, limited by discharge power and energy above minimum state of charge. Remaining load is assigned in ascending marginal-cost order. Any remaining deficit is explicit unserved load.

Reserve capacity is remaining firm headroom plus energy-backed battery discharge headroom. Reserve margin is that capacity divided by demand. Below 10% is an advisory warning, not a grid-code compliance test.

## Chronological horizon planning

POST /api/horizon validates a bounded list of hourly demand and renewable availability pairs. sage.horizon.optimize_horizon reuses the existing single-interval optimizer, reconstructing the scenario with the prior interval's resulting battery SOC. It returns per-interval dispatch records and cumulative energy, reliability, cost and emissions metrics.

The dashboard's 24-hour synthetic profile uses the same sequential planner, so the battery cannot independently reuse its starting energy in every forecast hour. The horizon algorithm is a sequential policy simulation, not a globally optimized unit-commitment or look-ahead solution.

## User interface and experience

The dependency-free browser application uses separate view sections for overview, dispatch, forecast, fleet, sensitivity and scenario comparison. The comparison view calls the same-origin `POST /api/compare` endpoint. Comparison history is stored in browser-tab `sessionStorage` and never sent back to the server except when a user explicitly reruns a stored scenario selection. `web/experience.css` provides the visual token layer, component motion, focus styles, responsive comparison layout and reduced-motion fallback.

## Scenario comparison

POST /api/compare accepts two or three distinct built-in scenario keys. sage.comparison.compare_scenarios runs the existing deterministic single-hour optimizer independently for each selected scenario using its configured defaults. The response reports individual reliability, renewable, cost, emissions, storage and generation metrics, plus separate metric extremes. It intentionally avoids a blended score or recommendation.

## Sensitivity analysis

POST /api/sensitivity validates a single varying MW parameter (demand or renewable availability), a finite inclusive range and 2–25 sample points. sage.analytics.analyze_sensitivity delegates every point to the existing single-hour optimizer. The non-swept parameter remains at the selected scenario default and each point begins with the scenario's initial battery state. Results contain per-point reliability, renewable share, cost, emissions, curtailment and storage indicators plus range summaries. This is an independent one-hour parameter sweep, not a coupled multi-variable optimizer.

## Operational observability

Each HTTP request receives a server-generated UUID-derived hexadecimal identifier returned in the `X-Request-ID` header. When optional access logging is enabled, the same identifier appears in the log line.

The MetricsRegistry uses a lock to protect aggregate counts and duration totals across the threaded HTTP server. `GET /api/metrics` returns uptime, total and in-flight requests, request counts by method, response counts by status, no-response counts and mean/total handler duration. It does not store paths, query strings, client addresses or bodies. Counters are process-local and reset on restart.

## Units and data

- Power: MW; energy over the one-hour interval: MWh.
- Cost: illustrative currency units per hour, accumulated over the horizon.
- Emissions: estimated metric tonnes per hour, accumulated over the horizon.
- Scenario values and generator characteristics are synthetic, not telemetry.

## Security boundary

The service binds to loopback by default, disables directory listing, limits and validates request bodies, avoids cross-origin access and emits restrictive security headers. It is a single-user local simulator with no authentication, TLS termination, persistent storage, tenancy or public deployment support. The metrics endpoint shares this boundary.

## Native implementation

cpp/include/sage/dispatch.hpp defines value types. cpp/src/dispatch.cpp implements validation and dispatch. main.cpp parses CLI inputs. CMake builds the library, executable and tests. The current multi-interval planner is implemented in the Python application service; the native C++ API remains a single-interval engine.
