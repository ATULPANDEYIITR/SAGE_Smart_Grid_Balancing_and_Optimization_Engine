# Architecture

SAGE has two execution surfaces over a shared, documented dispatch policy.

- Python standard-library HTTP service serves the dashboard and JSON API.
- C++17 library and CLI provide a native implementation and build-time validation.
- Static browser assets use same-origin requests; no external runtime services are needed.

## Python request path

1. main.py reads bind configuration from command-line arguments and process environment.
2. sage.server routes requests, validates size and shape, and serves static files beneath web/.
3. sage.service selects a deterministic scenario and builds a 24-point illustrative profile.
4. sage.models validates domain values and units.
5. sage.optimizer calculates renewable, battery and merit-order allocations plus reliability and cost indicators.

## Dispatch policy

Each interval represents one hour. Renewable generation supplies demand first. Excess renewable power charges storage within charge-power and capacity limits. Storage discharges against net load above 72% of firm nameplate capacity, limited by discharge power and energy above minimum state of charge. Remaining load is assigned in ascending marginal-cost order. Any remaining deficit is explicit unserved load.

Reserve capacity is remaining firm headroom plus energy-backed battery discharge headroom. Reserve margin is that capacity divided by demand. Below 10% is an advisory warning, not a grid-code compliance test.

## Units and data

- Power: MW; energy over the one-hour interval: MWh.
- Cost: illustrative currency units per hour.
- Emissions: estimated metric tonnes per hour from unit kg/MWh factors.
- Scenario values and generator characteristics are synthetic, not telemetry.

## Security boundary

The service binds to loopback by default, disables directory listing, limits and validates request bodies, avoids cross-origin access and emits restrictive security headers. It is a single-user local simulator with no authentication, TLS termination, persistent storage, tenancy or public deployment support.

## Native implementation

cpp/include/sage/dispatch.hpp defines value types. cpp/src/dispatch.cpp implements validation and dispatch. main.cpp parses CLI inputs. CMake builds the library, executable and tests.
