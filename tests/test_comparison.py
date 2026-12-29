import unittest

from sage.comparison import compare_scenarios
from sage.models import ValidationError


class ScenarioComparisonTests(unittest.TestCase):
    def test_compares_two_scenarios_and_returns_separate_metrics(self):
        result = compare_scenarios(["balanced", "peak"])
        self.assertEqual(result["comparison_count"], 2)
        self.assertEqual(
            [row["scenario"]["key"] for row in result["rows"]],
            ["balanced", "peak"],
        )
        for row in result["rows"]:
            self.assertIn("operating_cost_per_hour", row)
            self.assertIn("estimated_emissions_tonnes_per_hour", row)
            self.assertIn("reserve_margin_pct", row)
            self.assertIn("renewable_share_pct", row)
            self.assertIsInstance(row["generation_by_technology"], dict)
        self.assertEqual(
            set(result["extremes"]),
            {
                "lowest_modeled_cost",
                "lowest_modeled_emissions",
                "highest_renewable_share",
                "highest_reserve_margin",
            },
        )

    def test_compares_all_builtin_scenarios(self):
        result = compare_scenarios(["balanced", "peak", "surplus"])
        self.assertEqual(result["comparison_count"], 3)
        self.assertEqual(
            {row["scenario"]["key"] for row in result["rows"]},
            {"balanced", "peak", "surplus"},
        )

    def test_rejects_non_array_and_invalid_counts(self):
        for value in (None, "balanced", {}, [], ["balanced"], ["balanced", "peak", "surplus", "extra"]):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                compare_scenarios(value)

    def test_rejects_duplicate_scenario_keys(self):
        with self.assertRaises(ValidationError):
            compare_scenarios(["balanced", "balanced"])

    def test_rejects_non_string_keys(self):
        with self.assertRaises(ValidationError):
            compare_scenarios(["balanced", 7])

    def test_rejects_unknown_scenarios(self):
        with self.assertRaises(ValueError):
            compare_scenarios(["balanced", "unknown"])


if __name__ == "__main__":
    unittest.main()
