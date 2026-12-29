# Changelog

All notable SAGE changes are documented here.

## [1.4.0] - 2026-12-29

### Added
- `POST /api/compare` to compare two or three built-in operating scenarios.
- Side-by-side dispatch indicators for modeled cost, emissions, reserve margin, renewable share, shortage, storage and generation technology.
- Explicit metric extremes without a composite scenario score.
- Scenario comparison domain, API and validation tests.
- Scenario comparison API documentation.
- Interactive Scenario Compare workspace with normalized metric bars, comparison detail table and CSV export.
- Browser-tab comparison history with rerun and clear actions.
- Refreshed electric-accent dashboard visual system, connection state and live local clock.
- Added dashboard interface guide covering workspace navigation, keyboard access, session history and simulation boundaries.

### Changed
- Updated the service architecture and README with scenario comparison capabilities.


## [1.3.0] - 2026-12-29

### Added
- Bounded one-variable sensitivity sweeps for system demand and renewable availability.
- `POST /api/sensitivity` with 2–25 independently evaluated dispatch points.
- Per-point reserve, shortage, renewable share, operating cost, emissions, curtailment and battery-state metrics.
- Interactive Sensitivity Lab dashboard page and regression tests.
- Analytics contract and model limitation documentation.

### Changed
- Updated package and dashboard metadata to SAGE 1.3.0.
- Expanded the README and roadmap with sensitivity analysis.

## [1.2.0] - 2026-12-29

### Added
- Server-generated request correlation identifiers in the `X-Request-ID` response header.
- Thread-safe process-local HTTP request counters, status counts, in-flight counts and request-duration aggregates.
- `GET /api/metrics` for low-cardinality operational metrics.
- Optional access-log correlation using the request identifier.
- Observability guide and API/concurrency regression tests.
- Scheduled CodeQL analysis for Python, C++, JavaScript and GitHub Actions workflows.

### Changed
- Updated package and dashboard metadata to SAGE 1.2.0.
- Expanded the roadmap with staged reliability, API, testing, security, analytics and deployment opportunities.

### Security
- Metrics exclude request paths, query strings, client addresses and request bodies.
- CodeQL security-extended queries run on pushes and on a weekly schedule.

## [1.1.0] - 2026-12-28

### Added
- Chronological multi-interval dispatch planner for 1–168 hourly operating points.
- Battery state-of-charge continuity between consecutive intervals.
- POST /api/horizon for stateless custom horizon planning.
- Cumulative energy, shortage, reserve, operating cost and emissions summaries.
- State-aware 24-hour dashboard outlook, battery SOC trajectory and CSV export.

### Changed
- Dashboard forecast now reuses the chronological planner rather than evaluating each hour from the same initial battery state.
- Architecture, operations and safety documentation describe horizon behavior and its limitations.

## [1.0.0] - 2026-12-24

### Added
- Validated one-hour dispatch with renewable-first allocation, battery constraints and merit-order generation.
- Balanced, peak-stress and renewable-surplus scenarios.
- Reserve, shortage, curtailment, operating-cost and emissions indicators.
- Dependency-free Python API and responsive operations dashboard.
- Native C++17 library and command-line simulator.
- Python unit/API integration tests, C++ tests and GitHub Actions CI.
- Architecture, operations, safety, security and contribution documentation.

### Security
- Loopback binding by default, bounded request bodies, strict input validation and defensive browser headers.
- No credentials, live grid endpoints or third-party runtime dependencies.
