# SAGE — Smart Grid Balancing and Optimization Engine

**A local-first smart-grid dispatch simulator and decision-support dashboard.** SAGE models renewable-first supply, battery flexibility and merit-order generation dispatch. It provides single-hour dispatch, chronological multi-interval planning, reserve and shortage indicators, operating cost and emissions estimates through a responsive browser dashboard, a Python HTTP API and a native C++17 command-line engine.

> **Simulation boundary:** SAGE is not a SCADA, EMS, protection or plant-control system. It does not connect to live telemetry, issue switching orders or control utility assets. Scenario values are illustrative and must not be used as the sole basis for real-world dispatch or reliability decisions.

## Capabilities

- Renewable-first dispatch and merit-order thermal allocation.
- Battery charging from renewable surplus and constrained peak shaving.
- Balanced, evening peak and renewable-surplus scenarios.
- Chronological 1–168-hour planning with battery state of charge carried between intervals.
- Cumulative demand, served/unserved energy, renewable use, curtailment, operating cost and emissions estimates.
- State-aware 24-hour scenario outlook with battery SOC trajectory.
- CSV export of the dashboard forecast.
- Reliability signals: served/unserved load, reserve headroom and curtailment.
- Responsive electric-accent dashboard with dispatch, forecast, fleet, sensitivity and scenario comparison workspaces.
- Dependency-free Python API/server and native C++17 CLI/library.
- Process-local request correlation IDs, aggregate HTTP metrics and optional correlated access logs.
- Demand and renewable-availability sensitivity sweeps with reserve, shortage, cost and emissions analysis.
- Side-by-side comparison of built-in scenarios with transparent cost, emissions, reserve and renewable metrics.
- Automated CodeQL analysis for application code and GitHub Actions workflows.
- Python unit/API tests, horizon regression tests, observability concurrency tests, C++ tests and CI workflow.

## Requirements

- Python 3.11+ (standard library only).
- CMake 3.20+ and a C++17 compiler for the native engine.
- Modern browser.

## Quick start: dashboard

```bash
python main.py
```

Open http://127.0.0.1:8000. SAGE binds to loopback by default and needs no package installation or internet access.

Optional configuration:

```bash
SAGE_HOST=127.0.0.1 SAGE_PORT=8000 python main.py
```

Windows PowerShell:

```powershell
$env:SAGE_HOST = "127.0.0.1"
$env:SAGE_PORT = "8000"
python .\main.py
```

The .env.example file documents supported process variables. SAGE does not parse .env files automatically and does not require a dotenv package.

## Native C++ engine

```bash
cmake -S . -B build -DBUILD_TESTING=ON
cmake --build build --parallel
./build/sage-cli --demand 4200 --renewables 1700
```

Windows: run build\Debug\sage-cli.exe or build\Release\sage-cli.exe, depending on the CMake generator.

Example stress case:

```bash
./build/sage-cli --demand 5800 --renewables 1450
```

The CLI exits with code 2 when modeled resources cannot serve all demand, and code 1 for invalid arguments.

## Tests

```bash
python -m compileall -q main.py sage tests
python -m unittest discover -s tests -v
cmake -S . -B build -DBUILD_TESTING=ON
cmake --build build --parallel
ctest --test-dir build --output-on-failure
```

Or run **make test** where GNU Make is available. GitHub Actions runs Python checks on Python 3.11, 3.12 and 3.13, frontend syntax and contract checks, and the C++ build/tests. The separate CodeQL workflow analyzes Python, C++, JavaScript and GitHub Actions code on pushes and weekly.

## HTTP API

| Method | Path | Purpose |
|---|---|---|
| GET | /api/health | Service health and simulation mode |
| GET | /api/metrics | Process-local aggregate request counts and latency |
| GET | /api/scenarios | Scenario catalogue |
| GET | /api/dashboard?scenario=balanced | Dispatch, metrics and state-aware 24-hour profile |
| POST | /api/dispatch | Evaluate one-hour demand and renewable availability |
| POST | /api/horizon | Evaluate a chronological profile of 1–168 hourly intervals |
| POST | /api/sensitivity | Sweep demand or renewable availability across 2–25 independent dispatch points |\n| POST | /api/compare | Compare 2–3 built-in scenarios side by side |

Single-hour example:

```bash
curl -X POST http://127.0.0.1:8000/api/dispatch \
  -H "Content-Type: application/json" \
  -d '{"scenario":"peak","demand_mw":5100,"renewable_mw":1450}'
```

Chronological horizon example:

```bash
curl -X POST http://127.0.0.1:8000/api/horizon \
  -H "Content-Type: application/json" \
  -d '{"scenario":"balanced","intervals":[{"demand_mw":2500,"renewable_mw":3000},{"demand_mw":5800,"renewable_mw":1450}]}'
```

The horizon request accepts only scenario and intervals at the top level. Each interval must contain exactly demand_mw and renewable_mw. Unknown properties, non-finite values, booleans used as numbers and out-of-range values are rejected. Requests are limited to 16 KiB. See docs/HORIZON.md for the full contract and response fields.

All normal API and static responses include a server-generated `X-Request-ID` header. The identifier can be matched with access logs when `SAGE_ACCESS_LOG=1`. `GET /api/metrics` exposes low-cardinality aggregate counters without request paths, query strings, client addresses or body contents. Metrics are in-memory and reset when the process restarts. See docs/OBSERVABILITY.md.

Scenario comparison example:

```bash
curl -X POST http://127.0.0.1:8000/api/compare \
  -H "Content-Type: application/json" \
  -d '{"scenario_keys":["balanced","peak","surplus"]}'
```

The comparison endpoint evaluates each selected scenario independently using its configured defaults. It reports separate operating cost, emissions, reserve, renewable share, battery and generation indicators. It does not produce an arbitrary combined score or an operating recommendation. See docs/SCENARIO_COMPARISON.md.

Sensitivity example:

```bash
curl -X POST http://127.0.0.1:8000/api/sensitivity \
  -H "Content-Type: application/json" \
  -d '{"scenario":"balanced","parameter":"demand_mw","start":2500,"stop":6500,"points":9}'
```

The sensitivity endpoint supports only demand_mw and renewable_mw. Each point starts from the selected scenario's initial battery SOC; the other input remains fixed at its scenario default. Values are bounded and the sweep is limited to 25 points. See docs/ANALYTICS.md for the contract and assumptions.

## Dispatch model and units

Each dispatch interval is one hour. Power is MW; interval energy is MWh. Renewable output serves demand first. Renewable surplus charges storage within its power and energy limits. During high net load, the battery discharges against demand above 72% of modeled firm nameplate capacity, bounded by discharge power and minimum state of charge. Remaining load is assigned to generators in ascending marginal-cost order. Any shortage is shown explicitly.

Battery round-trip efficiency is split evenly across charging and discharging. The 10% reserve threshold is an advisory dashboard signal, not a grid-code compliance test. Static generator characteristics and profiles are synthetic assumptions. Cost values are illustrative currency units per hour; emissions are estimated metric tonnes per hour from kg/MWh factors.

The horizon planner runs this policy sequentially. The resulting battery SOC from one interval is the starting SOC for the next. It aggregates hourly energy, shortage, reserve, operating cost and emissions. It is not a globally optimized unit-commitment or look-ahead solution.

## Configuration

| Variable | Default | Description |
|---|---|---|
| SAGE_HOST | 127.0.0.1 | HTTP bind address |
| SAGE_PORT | 8000 | Port, 0–65535 |
| SAGE_ACCESS_LOG | 0 | Set to 1 to enable correlated request logs |

Binding to 0.0.0.0 exposes an unauthenticated service to the network. Do this only behind a trusted, access-controlled gateway. There is no authentication, TLS termination, multi-user tenancy or public deployment configuration.

## Architecture

```text
Browser (web/) ── same-origin HTTP ──> Python server (sage/server.py)
                                           |
                                           ├─ service/scenarios
                                           ├─ validated models/optimizer
                                           ├─ chronological horizon planner
                                           └─ request metrics/correlation

Native CLI (main.cpp) ──> C++17 dispatch library (cpp/)
```

See the architecture, horizon, analytics, scenario comparison, observability, operations and safety guides in docs/.

## Troubleshooting

- **Port in use:** run python main.py --port 8010.
- **Dashboard has no data:** confirm the process is running and open /api/health.
- **HTTP 400:** use finite numeric values within the model bounds; booleans are not numbers.
- **CMake cannot find a compiler:** install CMake 3.20+ and a C++17 compiler.
- **CLI exits 2:** modeled resources cannot cover demand; review the reported shortage.
- **Network exposure:** loopback is intentional. Do not expose the unauthenticated server directly to untrusted networks.

## Repository layout

- sage/ Python models, optimizer, chronological planner, sensitivity analytics, observability, scenarios, service and HTTP server.
- cpp/ C++17 library and native tests.
- web/ dashboard assets and local CSV export.
- tests/ Python unit, horizon, sensitivity, scenario comparison, API, frontend contract and observability tests.
- docs/ architecture, horizon, analytics, observability, operations and safety notes.
- PLAN.md, PROGRESS.md and CHANGELOG.md project records.

Read CONTRIBUTING.md before changes. Report security issues privately using SECURITY.md.
