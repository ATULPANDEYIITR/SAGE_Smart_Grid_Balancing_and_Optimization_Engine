from html.parser import HTMLParser
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]


class IdCollector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key == "id" and value is not None:
                self.ids.append(value)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)


class FrontendContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        cls.javascript = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
        parser = IdCollector()
        parser.feed(cls.html)
        cls.html_ids = parser.ids

    def test_html_element_ids_are_unique(self):
        duplicates = sorted(
            value for value in set(self.html_ids) if self.html_ids.count(value) > 1
        )
        self.assertEqual(duplicates, [])

    def test_javascript_dom_references_exist_in_html(self):
        references = set(
            re.findall(r'\$\("([A-Za-z0-9_-]+)"\)', self.javascript)
        )
        allowed_optional = {"engine-latency"}
        missing = sorted(references - set(self.html_ids) - allowed_optional)
        self.assertEqual(missing, [])

    def test_scenario_comparison_workspace_has_complete_controls(self):
        required = {
            "compare",
            "compare-scenario-options",
            "run-compare",
            "export-compare",
            "compare-feedback",
            "compare-results",
            "compare-visuals",
            "compare-rows",
            "compare-history",
            "clear-compare-history",
            "connection-status",
            "clock",
        }
        self.assertTrue(required.issubset(set(self.html_ids)))
        self.assertIn("/api/compare", self.javascript)
        self.assertIn("sessionStorage", self.javascript)

    def test_experience_stylesheet_is_loaded(self):
        self.assertIn('/experience.css', self.html)

    def test_chronological_forecast_controls_are_present(self):
        required = {
            "forecast",
            "forecastrows",
            "forecast-demand",
            "forecast-unserved",
            "socchart",
            "export-forecast",
        }
        self.assertTrue(required.issubset(set(self.html_ids)))

    def test_sensitivity_workspace_controls_are_present(self):
        required = {
            "sensitivity",
            "sensitivity-scenario",
            "sensitivity-parameter",
            "sensitivity-start",
            "sensitivity-stop",
            "sensitivity-points",
            "run-sensitivity",
            "sensitivityrows",
        }
        self.assertTrue(required.issubset(set(self.html_ids)))
        self.assertIn("/api/sensitivity", self.javascript)

    def test_csv_export_and_soc_chart_logic_are_present(self):
        self.assertIn("function exportForecast()", self.javascript)
        self.assertIn("function socChart(", self.javascript)
        self.assertIn("battery_soc_pct", self.javascript)


if __name__ == "__main__":
    unittest.main()
