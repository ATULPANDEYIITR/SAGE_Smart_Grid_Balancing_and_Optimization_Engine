import math
import unittest

from sage.analytics import MAX_SENSITIVITY_POINTS, analyze_sensitivity
from sage.models import ValidationError
from sage.scenarios import get_scenario


class SensitivityAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.scenario = get_scenario("balanced")

    def test_demand_sweep_returns_ordered_points_and_metrics(self):
        result = analyze_sensitivity(
            self.scenario, "demand_mw", 3000, 6000, points=7
        )
        self.assertEqual(result["point_count"], 7)
        self.assertEqual(
            [row["parameter_value_mw"] for row in result["rows"]],
            [3000, 3500, 4000, 4500, 5000, 5500, 6000],
        )
        self.assertIsNone(result["fixed_input"]["demand_mw"])
        self.assertEqual(result["fixed_input"]["renewable_mw"], 1700)
        self.assertIn("minimum_reserve_margin_pct", result["summary"])
        self.assertIn("maximum_unserved_load_mw", result["summary"])

    def test_renewable_sweep_holds_scenario_demand_constant(self):
        result = analyze_sensitivity(
            self.scenario, "renewable_mw", 0, 4000, points=5
        )
        self.assertEqual(result["fixed_input"]["demand_mw"], 4200)
        self.assertIsNone(result["fixed_input"]["renewable_mw"])
        self.assertEqual(
            [row["parameter_value_mw"] for row in result["rows"]],
            [0, 1000, 2000, 3000, 4000],
        )

    def test_sweep_reuses_dispatch_engine_outputs(self):
        result = analyze_sensitivity(
            self.scenario, "demand_mw", 4200, 4200, points=2
        )
        self.assertEqual(result["rows"][0]["status"], "balanced")
        self.assertAlmostEqual(
            result["rows"][0]["operating_cost_per_hour"],
            result["rows"][1]["operating_cost_per_hour"],
        )
        self.assertAlmostEqual(
            result["rows"][0]["reserve_margin_pct"],
            result["rows"][1]["reserve_margin_pct"],
        )

    def test_rejects_unsupported_parameter(self):
        with self.assertRaises(ValidationError):
            analyze_sensitivity(self.scenario, "battery_soc_mwh", 0, 1)

    def test_rejects_invalid_point_counts(self):
        for points in (True, 1, MAX_SENSITIVITY_POINTS + 1, 2.5, "5"):
            with self.subTest(points=points), self.assertRaises(ValidationError):
                analyze_sensitivity(self.scenario, "demand_mw", 1000, 5000, points)

    def test_rejects_non_finite_or_out_of_range_bounds(self):
        for start, stop in (
            (math.nan, 5000),
            (0, 5000),
            (1000, math.inf),
            (1000, 100001),
        ):
            with self.subTest(start=start, stop=stop), self.assertRaises(
                ValidationError
            ):
                analyze_sensitivity(self.scenario, "demand_mw", start, stop)

    def test_rejects_descending_range(self):
        with self.assertRaises(ValidationError):
            analyze_sensitivity(self.scenario, "renewable_mw", 3000, 1000)

    def test_rejects_boolean_bounds(self):
        with self.assertRaises(ValidationError):
            analyze_sensitivity(self.scenario, "demand_mw", True, 5000)


if __name__ == "__main__":
    unittest.main()
