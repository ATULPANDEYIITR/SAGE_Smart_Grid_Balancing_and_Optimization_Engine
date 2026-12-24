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

## Prioritized milestones

1. P0 Preserve and baseline the original repository.
2. P1 Implement validated Python and C++ dispatch engines.
3. P2 Build the local API and responsive operations dashboard.
4. P3 Add unit/integration tests, CMake/CTest and GitHub Actions.
5. P4 Finalize docs/configuration and verify published CI.

## Engineering decisions

- Python standard library avoids runtime dependency installation.
- C++17 remains a first-class native target.
- One-hour dispatch interval; MW and MWh are distinguished.
- Renewables serve load first; storage charges from surplus or discharges against peak net load; firm units follow ascending marginal cost.
- Reserve and emissions are scenario estimates, not grid-code determinations or telemetry.
- No cloud deployment by default; loopback is the safe local baseline.
