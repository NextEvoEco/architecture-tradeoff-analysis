"""Tests for deferred research-extension proposal generation."""

from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = REPO_ROOT / "skills" / "analyze-architecture-tradeoffs" / "scripts"
FIXTURE = REPO_ROOT / "tests" / "fixtures" / "research-extensions" / "input.json"
sys.path.insert(0, str(SCRIPT_DIR))

from propose_research_extensions import propose  # noqa: E402


class ResearchExtensionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.input_model = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_proposals_are_deterministic_and_deferred(self) -> None:
        first = propose(self.input_model)
        second = propose(self.input_model)
        self.assertEqual(first, second)
        self.assertEqual(first["status"], "deferred")
        self.assertEqual(first["maturity_level"], "research")
        self.assertEqual(len(first["proposals"]), 2)
        self.assertFalse(first["decision_boundary"]["autonomous_architecture_decision_allowed"])
        self.assertFalse(first["decision_boundary"]["prototype_execution_allowed"])
        self.assertEqual(first["decision_boundary"]["empirical_result_status"], "not_collected")
        self.assertEqual(first["decision_boundary"]["generalization_status"], "not_attempted")

    def test_unknown_and_conflicting_evidence_remain_visible(self) -> None:
        result = propose(self.input_model)
        statuses = {item["source_finding_id"]: item["status"] for item in result["proposals"]}
        self.assertEqual(statuses["finding-scale-out-unknown"], "deferred")
        self.assertEqual(statuses["finding-state-conflict"], "deferred")
        self.assertTrue(all(item["evidence_class"] == "unknown" for item in result["proposals"]))
        self.assertTrue(all(item["experiment"]["execution_status"] == "deferred" for item in result["proposals"]))
        self.assertTrue(all(item["experiment"]["authorization_required"] for item in result["proposals"]))
        rendered = json.dumps(result).lower()
        self.assertNotIn('"accepted_configuration', rendered)
        self.assertNotIn('"rank"', rendered)
        self.assertNotIn('"score"', rendered)

    def test_resolved_finding_is_not_silently_converted_to_research(self) -> None:
        invalid = copy.deepcopy(self.input_model)
        invalid["findings"][0]["status"] = "implemented"
        with self.assertRaisesRegex(ValueError, "unknown or conflicting"):
            propose(invalid)

    def test_missing_hypothesis_inputs_are_rejected(self) -> None:
        invalid = copy.deepcopy(self.input_model)
        invalid["findings"][0].pop("hypothesis")
        with self.assertRaisesRegex(ValueError, "hypothesis"):
            propose(invalid)


if __name__ == "__main__":
    unittest.main()
