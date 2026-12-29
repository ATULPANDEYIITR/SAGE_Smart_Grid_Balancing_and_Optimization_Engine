import json
import socket
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from sage.server import create_server


class ApiIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = create_server("127.0.0.1", 0)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = "http://127.0.0.1:" + str(cls.server.server_address[1])
        cls.port = cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def get(self, path):
        with urlopen(self.base + path, timeout=3) as response:
            return response.status, response.headers, json.loads(response.read())

    def post(self, path, body):
        request = Request(
            self.base + path,
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=3) as response:
                return response.status, json.loads(response.read())
        except HTTPError as error:
            return error.code, json.loads(error.read())

    def post_raw_json(self, path, body):
        request = Request(
            self.base + path,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=3) as response:
                return response.status, json.loads(response.read())
        except HTTPError as error:
            return error.code, json.loads(error.read())

    def raw_http_status(self, request_bytes):
        with socket.create_connection(("127.0.0.1", self.port), timeout=3) as conn:
            conn.settimeout(3)
            conn.sendall(request_bytes)
            conn.shutdown(socket.SHUT_WR)
            chunks = []
            while True:
                try:
                    chunk = conn.recv(4096)
                except ConnectionResetError:
                    break
                if not chunk:
                    break
                chunks.append(chunk)
        response = b"".join(chunks)
        status_line = response.split(b"\r\n", 1)[0]
        return int(status_line.split(b" ")[1])

    def test_health_and_security_headers(self):
        status, headers, payload = self.get("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(headers.get("X-Frame-Options"), "DENY")
        self.assertIn("default-src 'self'", headers.get("Content-Security-Policy"))
        self.assertEqual(len(headers.get("X-Request-ID", "")), 32)

    def test_request_correlation_ids_are_unique_per_request(self):
        _, first_headers, _ = self.get("/api/health")
        _, second_headers, _ = self.get("/api/health")
        first_id = first_headers.get("X-Request-ID", "")
        second_id = second_headers.get("X-Request-ID", "")
        self.assertEqual(len(first_id), 32)
        self.assertEqual(len(second_id), 32)
        self.assertNotEqual(first_id, second_id)
        self.assertTrue(all(char in "0123456789abcdef" for char in first_id + second_id))

    def test_metrics_endpoint_returns_low_cardinality_aggregates(self):
        self.get("/api/health")
        self.get("/api/scenarios")
        status, headers, payload = self.get("/api/metrics")
        self.assertEqual(status, 200)
        self.assertEqual(len(headers.get("X-Request-ID", "")), 32)
        metrics = payload["metrics"]
        self.assertGreaterEqual(metrics["requests_total"], 2)
        self.assertIn("GET", metrics["requests_by_method"])
        self.assertIn("200", metrics["responses_by_status"])
        self.assertGreaterEqual(metrics["uptime_seconds"], 0)
        self.assertGreaterEqual(metrics["average_duration_ms"], 0)
        self.assertNotIn("paths", metrics)
        self.assertNotIn("client_addresses", metrics)
        self.assertNotIn("request_bodies", metrics)

    def test_dashboard_returns_chronological_forecast(self):
        status, _, payload = self.get("/api/dashboard?scenario=peak")
        self.assertEqual(status, 200)
        self.assertEqual(payload["scenario"]["key"], "peak")
        self.assertEqual(len(payload["forecast"]), 24)
        self.assertIn("ending_battery_soc_mwh", payload["forecast_summary"])
        for previous, current in zip(payload["forecast"], payload["forecast"][1:]):
            self.assertAlmostEqual(
                current["battery_soc_before_mwh"],
                previous["battery_soc_mwh"],
            )

    def test_scenario_catalog(self):
        status, _, payload = self.get("/api/scenarios")
        self.assertEqual(status, 200)
        self.assertEqual(
            {item["key"] for item in payload["scenarios"]},
            {"balanced", "peak", "surplus"},
        )

    def test_valid_dispatch_post(self):
        status, payload = self.post(
            "/api/dispatch", {"scenario": "peak", "demand_mw": 5100}
        )
        self.assertEqual(status, 200)
        self.assertEqual(payload["dispatch"]["demand_mw"], 5100)

    def test_valid_horizon_post_carries_storage_state(self):
        status, payload = self.post(
            "/api/horizon",
            {
                "scenario": "balanced",
                "intervals": [
                    {"demand_mw": 2500, "renewable_mw": 3000},
                    {"demand_mw": 5800, "renewable_mw": 1450},
                ],
            },
        )
        self.assertEqual(status, 200)
        self.assertEqual(payload["plan"]["interval_count"], 2)
        first, second = payload["plan"]["intervals"]
        self.assertEqual(second["battery_soc_before_mwh"], first["battery_soc_mwh"])

    def test_horizon_rejects_invalid_interval_values(self):
        status, payload = self.post(
            "/api/horizon",
            {"intervals": [{"demand_mw": True, "renewable_mw": 100}]},
        )
        self.assertEqual(status, 400)
        self.assertIn("error", payload)

    def test_horizon_rejects_unknown_properties(self):
        status, payload = self.post(
            "/api/horizon",
            {"intervals": [], "unknown": True},
        )
        self.assertEqual(status, 400)
        self.assertIn("Unexpected field", payload["error"])

    def test_duplicate_json_properties_are_rejected(self):
        status, payload = self.post_raw_json(
            "/api/horizon",
            b'{"scenario":"balanced","scenario":"peak","intervals":[{"demand_mw":1,"renewable_mw":0}]}',
        )
        self.assertEqual(status, 400)
        self.assertIn("Duplicate JSON property", payload["error"])

    def test_non_finite_json_constants_are_rejected(self):
        status, payload = self.post_raw_json(
            "/api/horizon",
            b'{"intervals":[{"demand_mw":NaN,"renewable_mw":0}]}',
        )
        self.assertEqual(status, 400)
        self.assertIn("Non-finite JSON number", payload["error"])

    def test_duplicate_content_length_headers_are_rejected(self):
        body = b"{}"
        request = (
            b"POST /api/horizon HTTP/1.1\r\n"
            b"Host: localhost\r\n"
            b"Content-Type: application/json\r\n"
            b"Content-Length: 2\r\n"
            b"Content-Length: 2\r\n"
            b"Connection: close\r\n\r\n"
            + body
        )
        self.assertEqual(self.raw_http_status(request), 400)

    def test_transfer_encoding_is_rejected(self):
        request = (
            b"POST /api/horizon HTTP/1.1\r\n"
            b"Host: localhost\r\n"
            b"Content-Type: application/json\r\n"
            b"Content-Length: 2\r\n"
            b"Transfer-Encoding: chunked\r\n"
            b"Connection: close\r\n\r\n{}"
        )
        self.assertEqual(self.raw_http_status(request), 400)

    def test_invalid_payloads(self):
        for body in (
            {"demand_mw": -1},
            {"scenario": "missing"},
            {"scenario": "balanced", "unexpected": 1},
            ["invalid"],
        ):
            with self.subTest(body=body):
                status, payload = self.post("/api/dispatch", body)
                self.assertEqual(status, 400)
                self.assertIn("error", payload)

    def test_oversized_body(self):
        request = Request(
            self.base + "/api/dispatch",
            data=b"{" + b" " * 17000 + b"}",
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(HTTPError) as caught:
            urlopen(request, timeout=3)
        self.assertEqual(caught.exception.code, 413)

    def test_json_content_type_is_required(self):
        request = Request(
            self.base + "/api/dispatch",
            data=b"{}",
            headers={"Content-Type": "text/plain"},
            method="POST",
        )
        with self.assertRaises(HTTPError) as caught:
            urlopen(request, timeout=3)
        self.assertEqual(caught.exception.code, 415)

    def test_static_path_traversal_is_rejected(self):
        with self.assertRaises(HTTPError) as caught:
            urlopen(self.base + "/%2e%2e/README.md", timeout=3)
        self.assertEqual(caught.exception.code, 404)

    def test_valid_sensitivity_sweep(self):
        status, payload = self.post(
            "/api/sensitivity",
            {
                "scenario": "balanced",
                "parameter": "demand_mw",
                "start": 2500,
                "stop": 6000,
                "points": 8,
            },
        )
        self.assertEqual(status, 200)
        self.assertEqual(payload["parameter"], "demand_mw")
        self.assertEqual(payload["point_count"], 8)
        self.assertEqual(payload["rows"][0]["parameter_value_mw"], 2500)
        self.assertEqual(payload["rows"][-1]["parameter_value_mw"], 6000)

    def test_sensitivity_rejects_unknown_properties_and_invalid_parameter(self):
        for body in (
            {"parameter": "battery_soc_mwh", "start": 0, "stop": 100},
            {"parameter": "demand_mw", "start": 1000, "stop": 5000, "unexpected": 1},
        ):
            with self.subTest(body=body):
                status, payload = self.post("/api/sensitivity", body)
                self.assertEqual(status, 400)
                self.assertIn("error", payload)

    def test_scenario_comparison_returns_requested_scenarios(self):
        status, payload = self.post(
            "/api/compare",
            {"scenario_keys": ["balanced", "peak", "surplus"]},
        )
        self.assertEqual(status, 200)
        self.assertEqual(payload["comparison_count"], 3)
        self.assertEqual(
            {row["scenario"]["key"] for row in payload["rows"]},
            {"balanced", "peak", "surplus"},
        )
        self.assertIn("lowest_modeled_cost", payload["extremes"])

    def test_scenario_comparison_rejects_invalid_selection(self):
        for body in (
            {"scenario_keys": ["balanced"]},
            {"scenario_keys": ["balanced", "balanced"]},
            {"scenario_keys": ["balanced", "unknown"]},
            {"scenario_keys": ["balanced", "peak"], "extra": True},
        ):
            with self.subTest(body=body):
                status, payload = self.post("/api/compare", body)
                self.assertEqual(status, 400)
                self.assertIn("error", payload)

    def test_unknown_endpoint_is_rejected(self):
        status, payload = self.post("/api/unknown", {})
        self.assertEqual(status, 404)
        self.assertIn("error", payload)

    def test_static_dashboard_is_served(self):
        with urlopen(self.base + "/", timeout=3) as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(len(response.headers.get("X-Request-ID", "")), 32)
            self.assertIn(b"SAGE", response.read())


if __name__ == "__main__":
    unittest.main()
