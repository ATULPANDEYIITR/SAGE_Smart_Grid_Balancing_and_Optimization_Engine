"""Hardened dependency-free HTTP API and static asset server."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from .models import ValidationError
from .scenarios import scenario_catalog
from .service import dashboard_data, run_dispatch, run_horizon

WEB_ROOT = Path(__file__).resolve().parent.parent / "web"
MAX_BODY_BYTES = 16384


class Handler(BaseHTTPRequestHandler):
    server_version = "SAGE/1.0"
    sys_version = ""
    web_root = WEB_ROOT

    def safe_headers(self):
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
        if path not in {"/api/dispatch", "/api/horizon"}:
            self.respond({"error": "Endpoint not found"}, 404)
            return

        try:
            length_value = self.headers.get("Content-Length", "")
            length = int(length_value)
        except (TypeError, ValueError):
            self.respond({"error": "A valid Content-Length header is required"}, 411)
            return
        if length < 0 or length > MAX_BODY_BYTES:
            self.respond({"error": "Request body exceeds 16384 bytes"}, 413)
            return
        raw = self.rfile.read(length)
        if len(raw) != length:
            self.respond({"error": "Incomplete request body"}, 400)
            return
        if (
            self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
            != "application/json"
        ):
            self.respond({"error": "Content-Type must be application/json"}, 415)
            return
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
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
            else:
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
            super().log_message(fmt, *args)


def create_server(host="127.0.0.1", port=8000):
    if not isinstance(host, str) or not host.strip():
        raise ValueError("host must be a non-empty string")
    if isinstance(port, bool) or not isinstance(port, int) or not 0 <= port <= 65535:
        raise ValueError("port must be an integer from 0 to 65535")
    server = ThreadingHTTPServer((host, port), Handler)
    server.daemon_threads = True
    return server
