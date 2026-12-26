"""Tests for the declared deterministic L3 simulation."""

from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = REPO_ROOT / "skills" / "analyze-architecture-tradeoffs" / "scripts"
FIXTURE = REPO_ROOT / "tests" / "fixtures" / "simulation" / "input.json"
sys.path.insert(0, str(SCRIPT_DIR))

from simulate_workload import simulate  # noqa: E402


class SimulationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.input_model = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_simulation_is_reproducible_and_declared(self) -> None:
        first = simulate(self.input_model)
        second = simulate(self.input_model)
        self.assertEqual(first, second)
        self.assertEqual(first["status"], "generated")
        self.assertEqual(first["maturity_level"], "L3")
        self.assertEqual(first["model"]["model_id"], "deterministic_single_queue")
        self.assertTrue(first["assumptions"])
        self.assertTrue(first["trace"])

    def test_burst_phase_creates_simulated_backlog_without_measurement_claim(self) -> None:
        result = simulate(self.input_model)
        self.assertEqual(result["metrics"]["total_arrivals"]["value"], 600)
        self.assertEqual(result["metrics"]["total_completed"]["value"], 500)
        self.assertEqual(result["metrics"]["final_queue_depth"]["value"], 100)
        self.assertTrue(result["metrics"]["backlog_present"]["value"])
        self.assertTrue(all(item["evidence_class"] == "simulated" for item in result["metrics"].values()))
        self.assertNotIn("measured", json.dumps(result).lower())
        self.assertTrue(any("not a runtime measurement" in item for item in result["limitations"]))

    def test_phase_coverage_and_parameter_references_are_preserved(self) -> None:
        result = simulate(self.input_model)
        self.assertEqual(result["trace"][0]["start_seconds"], 0)
        self.assertEqual(result["trace"][-1]["end_seconds"], 60)
        self.assertIn("fixture:simulation:phase-burst", result["source_references"])
        self.assertEqual(result["parameters"]["duration_seconds"]["unit"], "seconds")

    def test_missing_phase_coverage_is_rejected(self) -> None:
        invalid = copy.deepcopy(self.input_model)
        invalid["parameters"]["phases"][-1]["end_seconds"] = 55
        with self.assertRaisesRegex(ValueError, "cover the complete duration"):
            simulate(invalid)

    def test_unknown_input_is_marked_partial(self) -> None:
        incomplete = copy.deepcopy(self.input_model)
        incomplete["parameters"]["service_rate_per_second"]["evidence_class"] = "unknown"
        result = simulate(incomplete)
        self.assertEqual(result["status"], "partial")


if __name__ == "__main__":
    unittest.main()
