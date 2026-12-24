# SAGE — Smart Grid Balancing and Optimization Engine

**A local-first smart-grid dispatch simulator and decision-support dashboard.** SAGE models renewable-first supply, battery flexibility and merit-order generation dispatch in a transparent one-hour interval. It reports reserve margin, unserved load, renewable curtailment, cost and emissions estimates through a responsive browser dashboard, a Python HTTP API and a native C++17 command-line engine.

> **Simulation boundary:** SAGE is not a SCADA, EMS, protection or plant-control system. It does not connect to live telemetry, issue switching orders or control utility assets. Scenario values are illustrative and must not be used as the sole basis for real-world dispatch or reliability decisions.

## Capabilities

- Renewable-first dispatch and merit-order thermal allocation.
- Battery charging from renewable surplus and constrained peak shaving.
- Balanced, evening peak and renewable-surplus scenarios.
- Reliability signals: served/unserved load, reserve headroom and curtailment.
- Modeled hourly operating cost and estimated emissions.
- Responsive browser dashboard with 24-hour scenario outlook, dispatch controls and fleet view.
- Dependency-free Python API/server and native C++17 CLI/library.
- Python unit/API integration tests, C++ tests and CI workflow.

## Requirements

- Python 3.11+ (standard library only).
- CMake 3.20+ and a C++17 compiler for the native engine.
- Modern browser.

## Quick start: dashboard

~~~bash
python main.py
~~~

Open http://127.0.0.1:8000. SAGE binds to loopback by default and needs no package installation or internet access.

Optional configuration:

~~~bash
SAGE_HOST=127.0.0.1 SAGE_PORT=8000 python main.py
~~~

Windows PowerShell:

~~~powershell
$env:SAGE_HOST = "127.0.0.1"
$env:SAGE_PORT = "8000"
python .\main.py
~~~

The .env.example file documents supported process variables. SAGE does not parse .env files automatically and does not require a dotenv package.

## Native C++ engine

~~~bash
cmake -S . -B build -DBUILD_TESTING=ON
cmake --build build --parallel
./build/sage-cli --demand 4200 --renewables 1700
~~~

Windows: run build\Debug\sage-cli.exe or build\Release\sage-cli.exe, depending on the CMake generator.

Example stress case:

~~~bash
./build/sage-cli --demand 5800 --renewables 1450
~~~

The CLI exits with code 2 when modeled resources cannot serve all demand, and code 1 for invalid arguments.

## Tests

~~~bash
python -m compileall -q main.py sage tests
python -m unittest discover -s tests -v
cmake -S . -B build -DBUILD_TESTING=ON
cmake --build build --parallel
ctest --test-dir build --output-on-failure
~~~

Or run **make test** where GNU Make is available. GitHub Actions runs Python checks, the C++ build/tests and a CLI smoke test on pushes and pull requests to main.

## HTTP API

| Method | Path | Purpose |
|---|---|---|
| GET | /api/health | Service health and simulation mode |
| GET | /api/scenarios | Scenario catalogue |
| GET | /api/dashboard?scenario=balanced | Dispatch, metrics and 24-hour profile |
| POST | /api/dispatch | Evaluate adjusted demand and renewable availability |

Example:

~~~bash
curl -X POST http://127.0.0.1:8000/api/dispatch \
  -H "Content-Type: application/json" \
  -d '{"scenario":"peak","demand_mw":5100,"renewable_mw":1450}'
~~~

The POST body accepts only scenario, demand_mw and renewable_mw. Unknown properties, non-finite values, booleans used as numbers and out-of-range values are rejected. Requests are limited to 16 KiB.

## Dispatch model and units

Each dispatch interval is one hour. Power is MW; interval energy is MWh. Renewable output serves demand first. Renewable surplus charges storage within its power and energy limits. During high net load, the battery discharges against demand above 72% of modeled firm nameplate capacity, bounded by discharge power and minimum state of charge. Remaining load is assigned to generators in ascending marginal-cost order. Any shortage is shown explicitly.

Battery round-trip efficiency is split evenly across charging and discharging. The 10% reserve threshold is an advisory dashboard signal, not a grid-code compliance test. Static generator characteristics and profiles are synthetic assumptions. Cost values are illustrative currency units per hour; emissions are estimated metric tonnes per hour from kg/MWh factors.

## Configuration

| Variable | Default | Description |
|---|---|---|
| SAGE_HOST | 127.0.0.1 | HTTP bind address |
| SAGE_PORT | 8000 | Port, 0–65535 |
| SAGE_ACCESS_LOG | 0 | Set to 1 to enable request logs |

Binding to 0.0.0.0 exposes an unauthenticated service to the network. Do this only behind a trusted, access-controlled gateway. There is no authentication, TLS termination, multi-user tenancy or public deployment configuration.

## Architecture

~~~text
Browser (web/) ── same-origin HTTP ──> Python server (sage/server.py)
                                           |
                                           ├─ service/scenarios
                                           └─ validated models/optimizer
Native CLI (main.cpp) ──> C++17 dispatch library (cpp/)
~~~

See the architecture, operations and safety guides in docs/.

## Troubleshooting

- **Port in use:** run python main.py --port 8010.
- **Dashboard has no data:** confirm the process is running and open /api/health.
- **HTTP 400:** use finite numeric values within the model bounds; booleans are not numbers.
- **CMake cannot find a compiler:** install CMake 3.20+ and a C++17 compiler.
- **CLI exits 2:** modeled resources cannot cover demand; review the reported shortage.
- **Network exposure:** loopback is intentional. Do not expose the unauthenticated server directly to untrusted networks.

## Repository layout

- sage/ Python models, optimizer, scenarios, service and HTTP server.
- cpp/ C++17 library and native tests.
- web/ dashboard assets.
- tests/ Python unit and API integration tests.
- docs/ architecture, operations and safety notes.
- PLAN.md, PROGRESS.md and CHANGELOG.md project records.

Read CONTRIBUTING.md before changes. Report security issues privately using SECURITY.md.
