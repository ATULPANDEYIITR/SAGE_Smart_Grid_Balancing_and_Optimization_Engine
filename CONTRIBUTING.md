# Contributing

## Scope

SAGE is a simulation and decision-support project. Preserve its separation from live utility control. Do not add SCADA write paths, plant-control commands, credentials or real-asset endpoints as incidental features.

## Development

- Python 3.11+; standard library only.
- CMake 3.20+ and a C++17 compiler for native changes.
- Run python -m unittest discover -s tests -v and cmake -S . -B build -DBUILD_TESTING=ON && cmake --build build --parallel && ctest --test-dir build --output-on-failure.

## Expectations

- Keep units in field names (_mw, _mwh, _pct, _per_mwh).
- Reject non-finite and out-of-range external values; do not silently clamp invalid API inputs.
- Keep algorithms deterministic and document assumptions.
- Add nominal, boundary and failure-path tests, including multi-interval SOC continuity and energy aggregation.
- Keep Python and C++ single-interval dispatch policies aligned.
- Preserve loopback binding and browser security headers.
- Use Conventional Commits (feat:, fix:, test:, docs:, build:, security:).

## Pull requests

Describe the engineering problem, model assumptions, visible behavior and verification. Include screenshots for material UI changes. Document any change to safety limitations.
