"""Hardened dependency-free HTTP API and static asset server."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
from pathlib import Path
import uuid
from urllib.parse import parse_qs, unquote, urlsplit

from .models import ValidationError
from .observability import MetricsRegistry
from .scenarios import scenario_catalog
from .service import dashboard_data, run_dispatch, run_horizon, run_sensitivity, run_scenario_comparison

WEB_ROOT = Path(__file__).resolve().parent.parent / "web"
MAX_BODY_BYTES = 16384


class StrictJsonError(ValueError):
    """Raised for ambiguous or non-standard JSON input."""


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise StrictJsonError(f"Duplicate JSON property: {key}")
        result[key] = value
    return result


def _reject_json_constant(value):
    raise StrictJsonError(f"Non-finite JSON number is not permitted: {value}")


class Handler(BaseHTTPRequestHandler):
    server_version = "SAGE/1.2"
    sys_version = ""
    web_root = WEB_ROOT

    def handle_one_request(self):
        self.request_id = uuid.uuid4().hex
        self._sage_status_code = 0
        started_at = self.server.metrics.start_request()
        try:
            super().handle_one_request()
        finally:
            self.server.metrics.finish_request(
                getattr(self, "command", None),
                self._sage_status_code,
                started_at,
            )

    def send_response_only(self, code, message=None):
        self._sage_status_code = code
        super().send_response_only(code, message)

    def safe_headers(self):
        self.send_header("X-Request-ID", self.request_id)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
        )
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "img-src 'self' data:; connect-src 'self'; object-src 'none'; "
            "base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
        )

    def respond(self, obj, status=200):
        body = json.dumps(obj, separators=(",", ":"), allow_nan=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.safe_headers()
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlsplit(self.path)
        if not path.path.startswith("/api/"):
            self.static(path.path)
            return
        if path.path == "/api/health":
            self.respond(
                {"status": "ok", "service": "sage-api", "mode": "simulation"}
            )
        elif path.path == "/api/metrics":
            self.respond({"metrics": self.server.metrics.snapshot()})
        elif path.path == "/api/scenarios":
            self.respond({"scenarios": scenario_catalog()})
        elif path.path == "/api/dashboard":
            try:
                self.respond(
                    dashboard_data(
                        parse_qs(path.query).get("scenario", ["balanced"])[0]
                    )
                )
            except ValueError as error:
                self.respond({"error": str(error)}, 400)
        else:
            self.respond({"error": "API endpoint not found"}, 404)

    def do_HEAD(self):
        path = urlsplit(self.path)
        if path.path.startswith("/api/"):
            self.respond({"error": "HEAD not supported for API resources"}, 405)
        else:
            self.static(path.path, True)

    def do_POST(self):
        path = urlsplit(self.path).path
        if path not in {"/api/dispatch", "/api/horizon", "/api/sensitivity", "/api/compare"}:
            self.respond({"error": "Endpoint not found"}, 404)
            return

        transfer_encodings = self.headers.get_all("Transfer-Encoding") or []
        if transfer_encodings:
            self.respond(
                {"error": "Transfer-Encoding is not supported; use Content-Length"},
                400,
            )
            return

        length_values = self.headers.get_all("Content-Length") or []
        if not length_values:
            self.respond({"error": "A valid Content-Length header is required"}, 411)
            return
        if len(length_values) != 1:
            self.respond({"error": "Exactly one Content-Length header is required"}, 400)
            return
        raw_length = length_values[0].strip()
        if not raw_length.isascii() or not raw_length.isdecimal():
            self.respond({"error": "Content-Length must be a non-negative integer"}, 411)
            return
        length = int(raw_length)
        if length > MAX_BODY_BYTES:
            self.respond({"error": "Request body exceeds 16384 bytes"}, 413)
            return

        raw = self.rfile.read(length)
        if len(raw) != length:
            self.respond({"error": "Incomplete request body"}, 400)
            return

        content_types = self.headers.get_all("Content-Type") or []
        if (
            len(content_types) != 1
            or content_types[0].split(";", 1)[0].strip().lower()
            != "application/json"
        ):
            self.respond({"error": "Exactly one application/json Content-Type is required"}, 415)
            return
        content_encodings = self.headers.get_all("Content-Encoding") or []
        if any(value.strip().lower() != "identity" for value in content_encodings):
            self.respond({"error": "Compressed request bodies are not supported"}, 415)
            return

        try:
            data = json.loads(
                raw.decode("utf-8"),
                object_pairs_hook=_unique_object,
                parse_constant=_reject_json_constant,
            )
        except UnicodeDecodeError:
            self.respond({"error": "Request body must be valid UTF-8 JSON"}, 400)
            return
        except StrictJsonError as error:
            self.respond({"error": str(error)}, 400)
            return
        except json.JSONDecodeError:
            self.respond({"error": "Request body must be valid UTF-8 JSON"}, 400)
            return

        if not isinstance(data, dict):
            self.respond({"error": "Request body must be a JSON object"}, 400)
            return
        if not isinstance(data.get("scenario", "balanced"), str):
            self.respond({"error": "scenario must be a string"}, 400)
            return

        try:
            if path == "/api/dispatch":
                extra = set(data) - {"scenario", "demand_mw", "renewable_mw"}
                if extra:
                    raise ValidationError(
                        "Unexpected field(s): " + ", ".join(sorted(extra))
                    )
                self.respond(
                    run_dispatch(
                        data.get("scenario", "balanced"),
                        data.get("demand_mw"),
                        data.get("renewable_mw"),
                    )
                )
            elif path == "/api/horizon":
                extra = set(data) - {"scenario", "intervals"}
                if extra:
                    raise ValidationError(
                        "Unexpected field(s): " + ", ".join(sorted(extra))
                    )
                self.respond(
                    run_horizon(
                        data.get("scenario", "balanced"),
                        data.get("intervals"),
                    )
                )
            elif path == "/api/sensitivity":
                extra = set(data) - {"scenario", "parameter", "start", "stop", "points"}
                if extra:
                    raise ValidationError(
                        "Unexpected field(s): " + ", ".join(sorted(extra))
                    )
                self.respond(
                    run_sensitivity(
                        data.get("scenario", "balanced"),
                        data.get("parameter"),
                        data.get("start"),
                        data.get("stop"),
                        data.get("points", 9),
                    )
                )
            else:
                extra = set(data) - {"scenario_keys"}
                if extra:
                    raise ValidationError(
                        "Unexpected field(s): " + ", ".join(sorted(extra))
                    )
                self.respond(run_scenario_comparison(data.get("scenario_keys")))
        except (ValidationError, ValueError) as error:
            self.respond({"error": str(error)}, 400)

    def static(self, requested, head=False):
        name = unquote(requested)
        if "\x00" in name:
            self.respond({"error": "Invalid path"}, 400)
            return
        target = (self.web_root / (name.lstrip("/") or "index.html")).resolve()
        root = self.web_root.resolve()
        try:
            target.relative_to(root)
        except ValueError:
            self.respond({"error": "Not found"}, 404)
            return
        if target.is_dir():
            target = target / "index.html"
        if not target.is_file():
            self.respond({"error": "Not found"}, 404)
            return
        try:
            body = target.read_bytes()
        except OSError:
            self.respond({"error": "Unable to read resource"}, 500)
            return
        kind = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        if kind.startswith("text/") or kind in {
            "application/javascript",
            "application/json",
        }:
            kind += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.safe_headers()
        self.end_headers()
        if not head:
            self.wfile.write(body)

    def log_message(self, fmt, *args):
        if os.environ.get("SAGE_ACCESS_LOG", "0").lower() in {
            "1",
            "true",
            "yes",
        }:
            super().log_message(
                "%s request_id=%s",
                fmt % args,
                getattr(self, "request_id", "unavailable"),
            )


def create_server(host="127.0.0.1", port=8000):
    if not isinstance(host, str) or not host.strip():
        raise ValueError("host must be a non-empty string")
    if isinstance(port, bool) or not isinstance(port, int) or not 0 <= port <= 65535:
        raise ValueError("port must be an integer from 0 to 65535")
    server = ThreadingHTTPServer((host, port), Handler)
    server.daemon_threads = True
    server.metrics = MetricsRegistry()
    return server
