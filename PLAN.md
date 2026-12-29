# SAGE delivery plan

## Product boundary

SAGE is a local-first grid dispatch simulation and decision-support application. It models renewable integration, storage flexibility, merit-order generation, reserve estimates and illustrative operating metrics. It is not connected to utility control systems.

## Definition of done

- [x] Validate finite, bounded inputs and explicit engineering units.
- [x] Dispatch renewable supply first and constrain storage by energy and power limits.
- [x] Dispatch firm generation by marginal cost and report shortages transparently.
- [x] Report curtailment, reserve, modeled cost and emissions estimates.
- [x] Provide a dependency-free local Python API and responsive browser dashboard.
- [x] Provide a native C++17 engine and CLI.
- [x] Cover domain behavior and API failure modes with automated tests.
- [x] Configure CI for Python checks and C++ build/tests.
- [x] Document setup, configuration, architecture, operations, safety and troubleshooting.
- [x] Bind locally by default and avoid credentials or production endpoints.
- [x] Record clean-directory verification and remaining environmental limitations in PROGRESS.md.
- [x] Add chronological 1–168 interval planning with SOC carried between hourly intervals.
- [x] Expose custom horizon planning through the Python API.
- [x] Use chronological state transitions in the 24-hour dashboard outlook.
- [x] Add horizon aggregation and CSV forecast export.
- [x] Add per-request correlation identifiers and aggregate in-process HTTP metrics.
- [x] Add concurrency, aggregation, API and documentation tests for observability.
- [x] Add a bounded one-variable demand/renewable sensitivity-analysis engine and API.
- [x] Integrate a sensitivity-analysis workspace into the browser dashboard with regression coverage.\n- [x] Add transparent side-by-side scenario comparison API, service module and domain tests.\n- [x] Add an interactive scenario comparison workspace with analysis history, CSV export and session-local reruns.

## Prioritized development roadmap

The roadmap is intentionally scoped to grid simulation, engineering quality and a safe local decision-support boundary. Observability is delivered in SAGE 1.2 and sensitivity analysis in SAGE 1.3. Remaining opportunities require their own reviewable milestones.

| Priority | Area | Development opportunity | Intended outcome |
|---|---|---|---|
| P0 | Observability | Request IDs, aggregate request and latency metrics | Trace local API failures without storing user payloads |
| P0 | Observability | Correlated structured logs and configurable log levels | Reliable diagnosis across API requests |
| P0 | Reliability | Bounded request concurrency and backpressure | Predictable resource use under concurrent calls |
| P0 | Reliability | Socket/read deadlines and graceful shutdown tests | Prevent stalled clients from holding server threads |
| P1 | API | Versioned API contract and explicit response schemas | Stable client compatibility |
| P1 | API | OpenAPI documentation generated from a maintained contract | Easier integration and contract review |
| P1 | Testing | Python/C++ dispatch parity tests | Detect model divergence |
| P1 | Testing | Long-horizon randomized invariant tests | Catch energy-balance and SOC edge cases |
| P1 | Security | Automated CodeQL/static analysis and security quality gates | Earlier detection of source-level risks |
| P1 | Security | SBOM generation and artifact provenance | Better supply-chain visibility |
| P1 | Frontend | Browser-level interaction and accessibility regression tests | Verify dashboard usability beyond syntax and DOM contracts |
| P1 | Performance | 168-hour and concurrent API benchmarks | Establish reproducible performance baselines |
| P2 | Scenarios | Versioned scenario profiles with validation | Reusable and auditable scenario configuration |
| P2 | Analytics | Scenario comparison endpoint | Delivered; browser workspace and export history in progress |
| P2 | Analytics | One-variable demand and renewable sweeps delivered; multi-variable storage sensitivities remain | Identify drivers of shortage, curtailment and cost |
| P2 | Forecasting | Ensemble forecasts and uncertainty bands | Represent forecast uncertainty rather than one deterministic path |
| P2 | Storage | Battery degradation, cycle throughput and replacement-cost estimates | More realistic storage economics |
| P2 | Generation | Ramp limits, minimum up/down times and startup costs | More operationally constrained dispatch |
| P2 | Reliability | Explicit reserve products and adequacy indicators | More useful reliability analysis with documented assumptions |
| P2 | Sustainability | Carbon budgets and cost/emissions trade-off analysis | Compare operational objectives |
| P3 | Network | Multi-node topology and DC power-flow constraints | Study congestion and network feasibility |
| P3 | Flexibility | Demand response and controllable load models | Extend balancing resources beyond generation and batteries |
| P3 | Optimization | Multi-asset portfolio and objective-weighted optimization | Compare economic, reliability and emissions objectives |
| P3 | Reporting | Reproducible scenario snapshots and report exports | Share simulation runs with provenance |
| P3 | Persistence | Optional database-backed experiment history | Retain scenarios and results without changing local-only defaults |
| P3 | Access control | Authentication, role-based authorization and audit trails | Support a separately secured multi-user deployment |
| P3 | Deployment | Container hardening, reverse-proxy examples, backups and monitoring | Prepare a reviewed non-production hosted environment |

## Engineering decisions

- Python standard library avoids runtime dependency installation.
- C++17 remains a first-class native single-interval target.
- One-hour dispatch interval; MW and MWh are distinguished.
- Renewables serve load first; storage charges from surplus or discharges against peak net load; firm units follow ascending marginal cost.
- Horizon planning reuses the deterministic single-interval policy and carries SOC between intervals; it is not globally optimized.
- Metrics are in-process only and deliberately avoid path, client and payload labels.
- Reserve and emissions are scenario estimates, not grid-code determinations or telemetry.
- No cloud deployment by default; loopback is the safe local baseline.
