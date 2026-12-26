"""Tests for deterministic L2 resource modeling."""

from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = REPO_ROOT / "skills" / "analyze-architecture-tradeoffs" / "scripts"
FIXTURE = REPO_ROOT / "tests" / "fixtures" / "resource-model" / "input.json"
sys.path.insert(0, str(SCRIPT_DIR))

from model_resource_efficiency import model  # noqa: E402


class ResourceModelTests(unittest.TestCase):
    def setUp(self) -> None:
        self.input_model = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_model_is_deterministic_and_preserves_layers(self) -> None:
        first = model(self.input_model)
        second = model(self.input_model)
        self.assertEqual(first, second)
        self.assertEqual(first["status"], "generated")
        resources = first["resource_profiles"][0]["resources"]
        self.assertIn("allocation", resources["cpu"])
        self.assertIn("usage", resources["cpu"])
        self.assertIn("billing", resources["cpu"])
        self.assertEqual(resources["cpu"]["allocation"]["value"], 2)
        self.assertEqual(resources["cpu"]["billing"]["unit"], "CPU-hours")

    def test_formulas_and_unit_conversions_are_explicit(self) -> None:
        result = model(self.input_model)
        calculations = {(item["metric"], item["unit"]): item for item in result["calculations"]}
        self.assertEqual(calculations[("cpu_allocation_consumption", "CPU-hours")]["value"], 2)
        self.assertEqual(calculations[("memory_allocation_consumption", "GiB-hours")]["value"], 1)
        self.assertEqual(calculations[("network_usage_transfer", "GiB")]["value"], 1)
        self.assertEqual(calculations[("cpu_utilization_ratio", "ratio")]["value"], 0.25)
        self.assertTrue(all(item["evidence_class"] == "calculated" for item in result["calculations"]))
        self.assertIn("duration_seconds", calculations[("cpu_allocation_consumption", "CPU-hours")]["formula"])

    def test_cost_terms_and_sensitivity_ranges_are_composed_from_inputs(self) -> None:
        scenario = model(self.input_model)["workload_scenarios"][0]
        self.assertEqual(scenario["cost_summary"]["totals_by_currency"]["USD"], 11)
        self.assertEqual(scenario["cost_summary"]["cost_per_workload_unit"]["USD"], 0.011)
        duration_range = next(item for item in scenario["sensitivity_ranges"] if item["parameter"] == "duration")
        self.assertEqual(duration_range["canonical_minimum"], 1800)
        self.assertEqual(duration_range["canonical_maximum"], 7200)
        self.assertEqual(duration_range["canonical_unit"], "seconds")

    def test_missing_inputs_remain_explicitly_limited(self) -> None:
        incomplete = copy.deepcopy(self.input_model)
        incomplete["scenarios"][0].pop("duration")
        incomplete["scenarios"][0]["cost_terms"].append(
            {
                "term_id": "hourly-unknown",
                "category": "operational",
                "basis": "per_hour",
                "amount": 2,
                "currency": "USD",
                "source_references": ["fixture:cost:hourly-unknown"],
            }
        )
        result = model(incomplete)
        self.assertEqual(result["status"], "partial")
        self.assertTrue(any("Duration is missing" in item for item in result["limitations"]))
        self.assertIn("hourly-unknown", result["workload_scenarios"][0]["cost_summary"]["unresolved_terms"])

    def test_invalid_unit_is_rejected(self) -> None:
        invalid = copy.deepcopy(self.input_model)
        invalid["components"][0]["resource_observations"][0]["unit"] = "GiB"
        with self.assertRaisesRegex(ValueError, "incompatible"):
            model(invalid)


if __name__ == "__main__":
    unittest.main()
