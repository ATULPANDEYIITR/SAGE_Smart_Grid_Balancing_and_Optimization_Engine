import unittest
from concurrent.futures import ThreadPoolExecutor

from sage.observability import MetricsRegistry


class MetricsRegistryTests(unittest.TestCase):
    def test_empty_snapshot_has_stable_schema(self):
        metrics = MetricsRegistry().snapshot()
        self.assertEqual(metrics["requests_total"], 0)
        self.assertEqual(metrics["requests_in_flight"], 0)
        self.assertEqual(metrics["requests_without_response"], 0)
        self.assertEqual(metrics["requests_by_method"], {})
        self.assertEqual(metrics["responses_by_status"], {})
        self.assertEqual(metrics["average_duration_ms"], 0.0)

    def test_records_methods_statuses_and_duration(self):
        registry = MetricsRegistry()
        started = registry.start_request()
        registry.finish_request("get", 200, started)
        registry.finish_request("POST", 400, registry.start_request())
        snapshot = registry.snapshot()
        self.assertEqual(snapshot["requests_total"], 2)
        self.assertEqual(snapshot["requests_by_method"], {"GET": 1, "POST": 1})
        self.assertEqual(snapshot["responses_by_status"], {"200": 1, "400": 1})
        self.assertGreaterEqual(snapshot["duration_total_ms"], 0.0)
        self.assertGreaterEqual(snapshot["average_duration_ms"], 0.0)

    def test_tracks_requests_that_never_receive_a_response(self):
        registry = MetricsRegistry()
        registry.finish_request(None, 0, registry.start_request())
        snapshot = registry.snapshot()
        self.assertEqual(snapshot["requests_total"], 1)
        self.assertEqual(snapshot["requests_without_response"], 1)
        self.assertEqual(snapshot["requests_by_method"], {"UNKNOWN": 1})
        self.assertEqual(snapshot["responses_by_status"], {})

    def test_concurrent_updates_are_not_lost(self):
        registry = MetricsRegistry()

        def record_one(_):
            started = registry.start_request()
            registry.finish_request("GET", 200, started)

        with ThreadPoolExecutor(max_workers=12) as pool:
            list(pool.map(record_one, range(600)))

        snapshot = registry.snapshot()
        self.assertEqual(snapshot["requests_total"], 600)
        self.assertEqual(snapshot["requests_in_flight"], 0)
        self.assertEqual(snapshot["requests_by_method"], {"GET": 600})
        self.assertEqual(snapshot["responses_by_status"], {"200": 600})

    def test_snapshot_is_detached_from_internal_counters(self):
        registry = MetricsRegistry()
        registry.finish_request("GET", 200, registry.start_request())
        snapshot = registry.snapshot()
        snapshot["requests_by_method"]["GET"] = 999
        snapshot["responses_by_status"]["200"] = 999
        fresh = registry.snapshot()
        self.assertEqual(fresh["requests_by_method"]["GET"], 1)
        self.assertEqual(fresh["responses_by_status"]["200"], 1)


if __name__ == "__main__":
    unittest.main()
