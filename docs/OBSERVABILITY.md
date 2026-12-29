# Operational observability

SAGE 1.2 adds process-local HTTP request correlation and aggregate metrics. The feature is designed for local simulation troubleshooting and does not require a database, telemetry agent or third-party package.

## Request correlation

Every request handled by the SAGE server receives a server-generated 32-character hexadecimal request identifier. The response includes it in the `X-Request-ID` header. The identifier is generated for each request and is not accepted from an incoming client header, preventing callers from choosing another request's correlation value.

When `SAGE_ACCESS_LOG=1`, the standard access log includes the request identifier. Access logging remains disabled by default. Do not place sensitive operational information in URLs or logs.

## Aggregate metrics endpoint

Call `GET /api/metrics`. The response contains a `metrics` object with:

| Field | Meaning |
|---|---|
| `uptime_seconds` | Seconds since this server process created its metrics registry |
| `requests_total` | Completed handler requests recorded by this process |
| `requests_in_flight` | Requests currently being handled |
| `requests_without_response` | Requests that ended without an HTTP response |
| `requests_by_method` | Aggregate request counts by HTTP method |
| `responses_by_status` | Aggregate response counts by HTTP status |
| `duration_total_ms` | Sum of measured handler durations in milliseconds |
| `average_duration_ms` | Mean handler duration over completed requests |

The metrics snapshot is process-local and in-memory. Counters reset when the process restarts and are not shared across multiple SAGE processes. The snapshot is captured while the metrics request itself is in flight, so that request is added to completed counters after its response finishes.

Metric labels deliberately exclude request paths, query strings, client addresses and request bodies. This keeps the endpoint low-cardinality and avoids collecting user-supplied scenario details.

## Operational use

- Use `X-Request-ID` to correlate a browser/API response with an enabled local access log.
- Inspect `/api/health` for basic liveness and `/api/metrics` for process-local traffic and latency aggregates.
- Compare aggregate latency across repeated runs; these values are observations, not service-level objectives.
- Restarting SAGE clears metrics. Export or collect snapshots externally if a durable history is required.

## Security and deployment boundary

The endpoint has no authentication because SAGE is a single-user local simulator. It is available only on the same listener as the existing API. Keep the default loopback bind address. Do not expose `/api/metrics` or any other SAGE endpoint directly to an untrusted network. A future shared deployment requires a separately reviewed authentication, authorization, TLS, rate-control and metrics-export design.
