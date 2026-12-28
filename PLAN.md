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

## Prioritized next milestones

1. P0 Preserve the baseline and original backup branch.
2. P1 Maintain parity between Python and native C++ single-interval engines.
3. P2 Expand long-horizon property and performance tests.
4. P3 Add scenario comparison and sensitivity analysis.
5. P4 Improve security and HTTP request-framing validation.
6. P5 Expand CI quality gates and artifact reporting.
7. P6 Evaluate optional persistence and authenticated multi-user operation only with a separate deployment threat model.

## Engineering decisions

- Python standard library avoids runtime dependency installation.
- C++17 remains a first-class native single-interval target.
- One-hour dispatch interval; MW and MWh are distinguished.
- Renewables serve load first; storage charges from surplus or discharges against peak net load; firm units follow ascending marginal cost.
- Horizon planning reuses the deterministic single-interval policy and carries SOC between intervals; it is not globally optimized.
- Reserve and emissions are scenario estimates, not grid-code determinations or telemetry.
- No cloud deployment by default; loopback is the safe local baseline.
