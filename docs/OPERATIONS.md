# Operations guide

## Local startup

Run python main.py from the repository root. The service binds to 127.0.0.1:8000. Stop with Ctrl+C. Set SAGE_HOST and SAGE_PORT in the process environment to override defaults. SAGE does not load .env files automatically.

## Health check

Call GET /api/health. A healthy process returns status: ok, service: sage-api and mode: simulation. The dashboard reads GET /api/dashboard.

## Scenarios

- balanced: moderate demand and renewable availability.
- peak: higher demand and lower renewable availability to exercise storage and firm capacity.
- surplus: lower demand and high renewable availability to exercise charging and curtailment.

Use the Dispatch Studio sliders to adjust one-hour operating points. The Forecast page shows a deterministic 24-hour synthetic profile whose battery SOC is carried chronologically between intervals. Export that profile as CSV for offline inspection.

## Multi-interval API

POST /api/horizon accepts a JSON object with an optional scenario name and an intervals array. Each array item must contain finite numeric demand_mw and renewable_mw fields. The accepted horizon is 1–168 hourly intervals. See HORIZON.md for the complete request and response contract.

Each request starts from the scenario's configured battery SOC. Within the request, SOC flows from one interval into the next. Separate requests do not share state and no results are stored.

## Logs

Request logging is disabled by default. Set SAGE_ACCESS_LOG=1 to enable standard HTTP request logs. Do not place sensitive operational data in this simulator.

## Tests and build

Run make test where GNU Make is available, or use the Python and CMake commands in the README. CMake output is written to ignored build/.

## Deployment posture

No cloud deployment is configured. SAGE is a local workstation tool. Non-loopback binding exposes an unauthenticated service. Public or enterprise deployment requires an authenticated reverse proxy, TLS, segmentation, authorization, rate controls, audit requirements and separate security review. Do not deploy this simulator into a production OT/SCADA control plane.
