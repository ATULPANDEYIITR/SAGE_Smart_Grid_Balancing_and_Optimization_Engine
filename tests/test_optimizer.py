import math
import unittest
from sage.models import GridScenario, ValidationError
from sage.optimizer import optimize_dispatch
from sage.scenarios import get_scenario

class DispatchTests(unittest.TestCase):
    def test_balanced_scenario_is_fully_served(self):
        result = optimize_dispatch(get_scenario("balanced"))
        self.assertEqual(result["status"], "balanced")
        self.assertEqual(result["unserved_load_mw"], 0.0)
        self.assertAlmostEqual(result["served_load_mw"], 4200)
    def test_surplus_charges_battery_and_reports_curtailment(self):
        result = optimize_dispatch(get_scenario("surplus"))
        self.assertEqual(result["battery"]["mode"], "charging")
        self.assertAlmostEqual(result["battery"]["charge_mw"], 350)
        self.assertGreater(result["renewable"]["curtailed_mw"], 0)
        self.assertLessEqual(result["battery"]["soc_after_mwh"], result["battery"]["capacity_mwh"])
    def test_peak_uses_storage_and_shows_tight_reserve(self):
        result = optimize_dispatch(get_scenario("peak"))
        self.assertGreater(result["battery"]["discharge_mw"], 0)
        self.assertEqual(result["status"], "constrained")
        self.assertGreater(result["metrics"]["reserve_margin_pct"], 0)
        self.assertLess(result["metrics"]["reserve_margin_pct"], 10)
    def test_merit_order_dispatches_low_cost_units_first(self):
        rows = optimize_dispatch(get_scenario("balanced"))["generators"]
        positive = [row["name"] for row in rows if row["dispatched_mw"] > 0]
        self.assertEqual(positive, ["Nuclear fleet", "Hydro fleet", "Coal fleet"])
        self.assertEqual(rows[-1]["dispatched_mw"], 0)
    def test_shortage_is_reported_not_hidden(self):
        result = optimize_dispatch(get_scenario("peak"), demand_mw=10000, renewable_mw=0)
        self.assertEqual(result["status"], "critical")
        self.assertGreater(result["unserved_load_mw"], 0)
    def test_rejects_negative_nonfinite_boolean_and_string_inputs(self):
        for invalid in (-1, math.nan, math.inf, True, "4200"):
            with self.subTest(value=invalid), self.assertRaises(ValidationError):
                optimize_dispatch(get_scenario("balanced"), demand_mw=invalid)
    def test_rejects_out_of_range_demand(self):
        with self.assertRaises(ValidationError):
            optimize_dispatch(get_scenario("balanced"), demand_mw=100001)
    def test_rejects_invalid_battery_state(self):
        base = get_scenario("balanced")
        with self.assertRaises(ValidationError):
            GridScenario(key=base.key, name=base.name, description=base.description,
                demand_mw=base.demand_mw, renewable_mw=base.renewable_mw,
                solar_mw=base.solar_mw, wind_mw=base.wind_mw,
                battery_capacity_mwh=base.battery_capacity_mwh,
                battery_soc_mwh=base.battery_capacity_mwh + 1,
                battery_min_soc_mwh=base.battery_min_soc_mwh,
                battery_max_charge_mw=base.battery_max_charge_mw,
                battery_max_discharge_mw=base.battery_max_discharge_mw,
                battery_round_trip_efficiency=base.battery_round_trip_efficiency,
                generators=base.generators)
    def test_metrics_are_finite(self):
        result = optimize_dispatch(get_scenario("peak"))
        self.assertTrue(math.isfinite(result["metrics"]["operating_cost_per_hour"]))
        self.assertTrue(math.isfinite(result["metrics"]["estimated_emissions_tonnes_per_hour"]))

if __name__ == "__main__":
    unittest.main()
