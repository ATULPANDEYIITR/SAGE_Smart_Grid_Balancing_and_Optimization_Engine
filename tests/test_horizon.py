import math
import unittest

from sage.horizon import MAX_HORIZON_INTERVALS, optimize_horizon
from sage.models import ValidationError
from sage.scenarios import get_scenario


class HorizonPlanningTests(unittest.TestCase):
    def setUp(self):
        self.scenario = get_scenario("balanced")

    def test_chronological_state_of_charge_is_carried_forward(self):
        plan = optimize_horizon(
            self.scenario,
            [
                {"demand_mw": 2500, "renewable_mw": 3000},
                {"demand_mw": 5800, "renewable_mw": 1450},
            ],
        )
        first, second = plan["intervals"]
        self.assertEqual(first["battery_soc_before_mwh"], 800.0)
        self.assertEqual(
            second["battery_soc_before_mwh"], first["battery_soc_mwh"]
        )
        self.assertGreater(first["battery_charge_mw"], 0)
        self.assertGreater(second["battery_discharge_mw"], 0)

    def test_horizon_summary_aggregates_hourly_energy_and_cost(self):
        plan = optimize_horizon(
            self.scenario,
            [
                {"demand_mw": 4200, "renewable_mw": 1700},
                {"demand_mw": 4000, "renewable_mw": 1800},
            ],
        )
        rows = plan["intervals"]
        summary = plan["summary"]
        self.assertEqual(plan["interval_count"], 2)
        self.assertAlmostEqual(
            summary["demand_energy_mwh"],
            sum(row["demand_mw"] for row in rows),
        )
        self.assertAlmostEqual(
            summary["served_energy_mwh"] + summary["unserved_energy_mwh"],
            summary["demand_energy_mwh"],
        )
        self.assertAlmostEqual(
            summary["operating_cost"],
            sum(row["operating_cost_per_hour"] for row in rows),
        )

    def test_battery_state_stays_within_operating_limits(self):
        profile = [
            {"demand_mw": 2500, "renewable_mw": 4000},
            {"demand_mw": 6500, "renewable_mw": 0},
        ] * 12
        plan = optimize_horizon(self.scenario, profile)
        for row in plan["intervals"]:
            self.assertGreaterEqual(
                row["battery_soc_mwh"],
                self.scenario.battery_min_soc_mwh - 0.01,
            )
            self.assertLessEqual(
                row["battery_soc_mwh"],
                self.scenario.battery_capacity_mwh + 0.01,
            )
        self.assertEqual(plan["interval_count"], 24)

    def test_shortage_and_reserve_warnings_are_aggregated(self):
        plan = optimize_horizon(
            self.scenario,
            [{"demand_mw": 10000, "renewable_mw": 0}],
        )
        self.assertEqual(plan["status"], "critical")
        self.assertEqual(plan["summary"]["critical_intervals"], 1)
        self.assertGreater(plan["summary"]["unserved_energy_mwh"], 0)
        self.assertTrue(plan["warnings"])

    def test_rejects_empty_and_oversized_horizons(self):
        for intervals in ([], [{}] * (MAX_HORIZON_INTERVALS + 1)):
            with self.subTest(size=len(intervals)), self.assertRaises(ValidationError):
                optimize_horizon(self.scenario, intervals)

    def test_rejects_non_list_and_non_object_points(self):
        for intervals in (None, "bad", {"demand_mw": 1}, [None]):
            with self.subTest(value=type(intervals).__name__), self.assertRaises(
                ValidationError
            ):
                optimize_horizon(self.scenario, intervals)

    def test_rejects_missing_extra_and_invalid_fields(self):
        invalid_profiles = (
            [{"demand_mw": 4200}],
            [{"demand_mw": 4200, "renewable_mw": 100, "extra": 1}],
            [{"demand_mw": True, "renewable_mw": 100}],
            [{"demand_mw": 4200, "renewable_mw": math.inf}],
            [{"demand_mw": 0, "renewable_mw": 100}],
        )
        for intervals in invalid_profiles:
            with self.subTest(intervals=intervals), self.assertRaises(ValidationError):
                optimize_horizon(self.scenario, intervals)


if __name__ == "__main__":
    unittest.main()
