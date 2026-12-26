"""Tests for deterministic dimension-level trade-off comparison."""

from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = REPO_ROOT / "skills" / "analyze-architecture-tradeoffs" / "scripts"
RECOMMENDATION = REPO_ROOT / "examples" / "minimal-requirements-only" / "architecture-options.json"
sys.path.insert(0, str(SCRIPT_DIR))

from compare_architecture_tradeoffs import compare  # noqa: E402


class TradeoffComparisonTests(unittest.TestCase):
    def setUp(self) -> None:
        self.recommendation = json.loads(RECOMMENDATION.read_text(encoding="utf-8"))

    def test_comparison_is_deterministic_and_does_not_rank(self) -> None:
        first = compare(self.recommendation, "modular_monolith")
        second = compare(self.recommendation, "modular_monolith")
        self.assertEqual(first, second)
        self.assertEqual(first["status"], "generated")
        self.assertTrue(first["alternative_configurations"])
        self.assertTrue(first["tradeoffs"])
        self.assertTrue(first["human_decision"]["required"])
        self.assertEqual(first["human_decision"]["status"], "not_recorded")
        rendered = json.dumps(first)
        self.assertNotIn('"rank"', rendered)
        self.assertNotIn('"score"', rendered)

    def test_independent_dimensions_are_compared(self) -> None:
        result = compare(self.recommendation, "modular_monolith")
        dimensions = {item["dimension"] for item in result["tradeoffs"]}
        self.assertEqual(
            dimensions,
            {
                "application_architecture",
                "interaction_model",
                "execution_model",
                "deployment_model",
                "infrastructure_management",
                "deployment_topology",
                "state_management",
                "scaling_model",
            },
        )
        self.assertIn("changed", {item["change"] for item in result["tradeoffs"]})
        for item in result["tradeoffs"]:
            self.assertTrue(item["source_references"])
            self.assertIn(item["evidence_class"], {"inferred", "unknown"})

    def test_excluded_options_remain_explicit_exclusions(self) -> None:
        recommendation = copy.deepcopy(self.recommendation)
        excluded = copy.deepcopy(recommendation["options"][0])
        excluded["configuration_id"] = "excluded-option"
        excluded["applicability"] = "excluded"
        excluded["exclusion_reason"] = "Fixture exclusion for a requested unsupported option."
        recommendation["options"].append(excluded)
        result = compare(recommendation, "modular_monolith")
        exclusion = next(item for item in result["exclusions"] if item["configuration_id"] == "excluded-option")
        self.assertEqual(exclusion["reason"], "Fixture exclusion for a requested unsupported option.")
        self.assertNotIn("excluded-option", {item["alternative_configuration_id"] for item in result["tradeoffs"]})

    def test_unknown_baseline_value_remains_unknown(self) -> None:
        recommendation = copy.deepcopy(self.recommendation)
        baseline = next(item for item in recommendation["options"] if item["configuration_id"] == "modular_monolith")
        baseline["dimensions"].pop("state_management")
        result = compare(recommendation, "modular_monolith")
        state_tradeoffs = [item for item in result["tradeoffs"] if item["dimension"] == "state_management"]
        self.assertTrue(state_tradeoffs)
        self.assertTrue(all(item["change"] == "unknown" for item in state_tradeoffs))
        self.assertEqual(result["status"], "partial")

    def test_supplied_human_decision_is_preserved_not_replaced(self) -> None:
        decision = {
            "decision_id": "DEC-001",
            "status": "accepted",
            "configuration_id": "event_driven_serverless",
        }
        result = compare(self.recommendation, "modular_monolith", decision)
        self.assertEqual(result["human_decision"]["status"], "accepted")
        self.assertEqual(result["human_decision"]["accepted_configuration_id"], "event_driven_serverless")


if __name__ == "__main__":
    unittest.main()
