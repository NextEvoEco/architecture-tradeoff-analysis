"""Tests for the deterministic Phase 2 architecture-option generator."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = REPO_ROOT / "skills" / "analyze-architecture-tradeoffs" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

from recommend_architecture_options import recommend  # noqa: E402


DRIVERS = REPO_ROOT / "examples" / "minimal-requirements-only" / "architecture-drivers.json"
OPTIONS = REPO_ROOT / "examples" / "minimal-requirements-only" / "architecture-options.json"


class ArchitectureRecommendationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.drivers = json.loads(DRIVERS.read_text(encoding="utf-8"))

    def test_fixture_matches_deterministic_recommendation(self) -> None:
        actual = recommend(
            self.drivers,
            ["modular_monolith", "containerized_services", "event_driven_serverless", "hybrid"],
        )
        expected = json.loads(OPTIONS.read_text(encoding="utf-8"))
        self.assertEqual(actual, expected)
        self.assertEqual(actual["status"], "incomplete_requirements")
        self.assertEqual(
            [option["configuration_id"] for option in actual["options"]],
            ["modular_monolith", "containerized_services", "event_driven_serverless", "hybrid"],
        )

    def test_dimensions_are_composed_not_exclusive_labels(self) -> None:
        result = recommend(self.drivers, ["modular_monolith", "event_driven_serverless", "hybrid"])
        options = {option["configuration_id"]: option for option in result["options"]}
        self.assertEqual(options["modular_monolith"]["dimensions"]["application_architecture"], "modular_monolith")
        self.assertEqual(options["modular_monolith"]["dimensions"]["deployment_model"], "containerized_application")
        self.assertEqual(options["event_driven_serverless"]["dimensions"]["execution_model"], "on_demand")
        self.assertIsInstance(options["hybrid"]["dimensions"]["deployment_model"], list)

    def test_elastic_scaling_claim_is_inferred_and_human_gate_remains_closed(self) -> None:
        result = recommend(self.drivers, ["event_driven_serverless"])
        scale_claim = result["options"][0]["requirements_satisfied"][0]
        self.assertEqual(scale_claim["question_id"], "NFR-SCALE-001")
        self.assertEqual(scale_claim["evidence_class"], "inferred")
        self.assertEqual(result["decision_gate"]["status"], "human_decision_required")
        self.assertIsNone(result["decision_gate"]["accepted_configuration_id"])
        self.assertFalse(result["decision_gate"]["code_assessment_allowed"])
        self.assertFalse(result["decision_gate"]["runtime_validation_allowed"])

    def test_unknown_requirements_remain_unknown(self) -> None:
        result = recommend(self.drivers, ["hybrid"])
        unknowns = result["options"][0]["unknown_requirements"]
        self.assertTrue(unknowns)
        self.assertTrue(all(item["evidence_class"] == "unknown" for item in unknowns))

    def test_unlisted_candidate_is_excluded_without_invention(self) -> None:
        result = recommend(self.drivers, ["unlisted_style", "hybrid"])
        self.assertEqual([item["configuration_id"] for item in result["options"]], ["hybrid"])
        self.assertEqual(result["exclusions"][0]["candidate_id"], "unlisted_style")
        self.assertIn("not silently invented", result["exclusions"][0]["reason"])

    def test_complete_drivers_can_be_ready_but_still_need_human_decision(self) -> None:
        complete = json.loads(json.dumps(self.drivers))
        complete["status"] = "normalized"
        complete["unknowns"] = []
        complete["clarifications"] = []
        for answer in complete["answers"]:
            answer["status"] = "answered"
        result = recommend(complete, ["containerized_services"])
        self.assertEqual(result["status"], "recommendation_ready")
        self.assertEqual(result["decision_gate"]["status"], "human_decision_required")


if __name__ == "__main__":
    unittest.main()
