# Security policy

## Scope

The default branch is the supported development target. SAGE is a local simulation and is not designed or certified for operational technology environments.

## Reporting

Do not publish credentials, sensitive infrastructure information or exploit details in public issues. Use GitHub private vulnerability reporting when available; otherwise contact the repository owner privately with the affected version, impact and safe reproduction details.

## Security design

- HTTP binds to 127.0.0.1 by default.
- The service has no authentication; do not expose it directly to untrusted networks.
- JSON bodies are limited to 16 KiB and validated before simulation.
- The API requires one unambiguous Content-Length and one application/json Content-Type header.
- Transfer-Encoding request bodies, compressed request bodies, duplicate JSON object properties and non-finite JSON constants are rejected.
- Static paths are resolved beneath the fixed web root; directory listing is disabled.
- Responses include restrictive Content Security Policy and defensive headers.
- Normal API/static responses include a server-generated X-Request-ID for correlation; client-supplied values are not trusted.
- The metrics endpoint reports aggregate methods, status codes and durations only; it excludes paths, client addresses and request contents.
- Metrics are in-process, unauthenticated and available on the same listener as the API. Preserve loopback binding.
- CodeQL analysis runs on pushes and weekly for Python, C++, JavaScript and GitHub Actions code. A completed scan is evidence of the configured scan running, not a guarantee that the application is vulnerability-free.
- No secrets or production credentials are required or stored.

## OT boundary

Do not connect this project to live OT/SCADA/EMS networks or use outputs as autonomous control signals. Future integration requires a separate threat model, authenticated access, authorization, transport security, independent engineering validation and formal operational approval.
