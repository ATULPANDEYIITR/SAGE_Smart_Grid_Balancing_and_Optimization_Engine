import json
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

    def test_health_and_security_headers(self):
        status, headers, payload = self.get("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(headers.get("X-Frame-Options"), "DENY")
        self.assertIn("default-src 'self'", headers.get("Content-Security-Policy"))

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
        self.assertEqual(
            second["battery_soc_before_mwh"], first["battery_soc_mwh"]
        )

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

    def test_unknown_endpoint_is_rejected(self):
        status, payload = self.post("/api/unknown", {})
        self.assertEqual(status, 404)
        self.assertIn("error", payload)

    def test_static_dashboard_is_served(self):
        with urlopen(self.base + "/", timeout=3) as response:
            self.assertEqual(response.status, 200)
            self.assertIn(b"SAGE", response.read())


if __name__ == "__main__":
    unittest.main()
