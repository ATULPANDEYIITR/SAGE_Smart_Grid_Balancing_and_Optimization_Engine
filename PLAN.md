# SAGE delivery plan

## Product boundary

SAGE (Smart Grid Balancing and Optimization Engine) is a local-first simulation and decision-support application. It models a single dispatch interval, evaluates renewable generation and battery flexibility, applies merit-order generation dispatch, estimates reserve margin, operating cost and emissions, and presents the result in an operator-oriented dashboard. It is not connected to utility control systems and must never be represented as an operational SCADA/EMS controller.

## Definition of done

- [ ] Domain inputs are validated, finite, bounded and explicit about units.
- [ ] Dispatch prioritizes renewable supply, uses storage within its energy limits, and dispatches thermal units by marginal cost.
- [ ] Unserved load, renewable curtailment, reserve margin, cost and estimated emissions are reported transparently.
- [ ] Python API and dashboard work without third-party runtime dependencies.
- [ ] Dashboard is responsive, keyboard usable and understandable without relying on color alone.
- [ ] Native C++17 engine builds and exposes the same core dispatch policy.
- [ ] Unit and API integration tests cover normal, boundary and failure paths.
- [ ] CI builds C++ and runs Python and C++ tests on pushes and pull requests.
- [ ] README, architecture, operations, safety, contribution and changelog documentation are complete.
- [ ] Configuration defaults to loopback; no secrets, live-grid credentials or production endpoints are included.
- [ ] Fresh-checkout instructions are reproducible and all local verification is recorded in PROGRESS.md.

## Prioritized milestones

1. **P0 — Preserve and baseline:** preserve the initial tree, inventory all files and record the runnable baseline.
2. **P1 — Dispatch domain:** implement validated models, deterministic optimization, scenario data and a native C++ reference implementation.
3. **P2 — Application experience:** expose the simulation through a hardened local HTTP API and responsive operations dashboard.
4. **P3 — Quality gates:** add Python/C++ unit and API tests, CMake/CTest integration and GitHub Actions.
5. **P4 — Operational readiness:** complete setup, configuration, safety, architecture, troubleshooting and release notes; run clean verification.

## Engineering decisions

- Python standard library is used for the local API and dashboard service to keep installation simple and avoid runtime supply-chain dependencies.
- C++17 remains a first-class native engine target, preserving the original repository's CMake/C++ direction.
- The simulation uses a one-hour dispatch interval. Energy state changes are therefore expressed in MWh for MW over one hour.
- Renewable generation is dispatched first; storage charges only from renewable surplus and discharges to shave high net-load intervals; firm generation follows ascending marginal cost.
- Reserve margin and emissions are estimates for scenario analysis, not grid-code compliance determinations or telemetry.
- No cloud deployment is enabled by default. The service binds to 127.0.0.1; public hosting would require an explicit security and operational review.
