"""Tests for the bounded L4 runtime-validation plan helper."""

from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = REPO_ROOT / "skills" / "analyze-architecture-tradeoffs" / "scripts"
FIXTURE = REPO_ROOT / "tests" / "fixtures" / "runtime-validation" / "input.json"
sys.path.insert(0, str(SCRIPT_DIR))

from plan_runtime_validation import plan  # noqa: E402


class RuntimeValidationPlanTests(unittest.TestCase):
    def setUp(self) -> None:
        self.input_model = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_plan_is_deterministic_and_keeps_execution_unrun(self) -> None:
        first = plan(self.input_model)
        second = plan(self.input_model)
        self.assertEqual(first, second)
        self.assertEqual(first["status"], "planned")
        self.assertEqual(first["maturity_level"], "L4")
        self.assertEqual(first["execution_boundary"]["execution_status"], "not_authorized")
        self.assertFalse(first["execution_boundary"]["modification_allowed"])
        self.assertTrue(first["checks"])
        self.assertTrue(all(item["status"] == "planned" for item in first["checks"]))
        self.assertTrue(all(item["evidence_class"] == "unknown" for item in first["metrics"]))
        self.assertNotIn("measurements", first)
        self.assertNotIn("passed", json.dumps(first).lower())

    def test_plan_requires_all_comparability_controls(self) -> None:
        invalid = copy.deepcopy(self.input_model)
        invalid["scenarios"][0]["comparability_controls"] = invalid["scenarios"][0]["comparability_controls"][:2]
        with self.assertRaisesRegex(ValueError, "service_quality"):
            plan(invalid)

    def test_non_accepting_human_decision_blocks_planning(self) -> None:
        blocked = copy.deepcopy(self.input_model)
        blocked["decision"]["status"] = "deferred"
        blocked["decision"]["decision_gate"]["runtime_validation_allowed"] = False
        result = plan(blocked)
        self.assertEqual(result["status"], "blocked_by_decision")
        self.assertFalse(result["decision_gate"]["runtime_validation_allowed"])
        self.assertEqual(result["checks"], [])
        self.assertEqual(result["execution_boundary"]["execution_status"], "not_applicable")

    def test_explicit_authorization_still_does_not_execute(self) -> None:
        authorized = copy.deepcopy(self.input_model)
        authorized["authorization"] = {
            "execution_authorized": True,
            "authorization_references": ["human-review:runtime-validation-001"],
        }
        result = plan(authorized)
        self.assertEqual(result["status"], "planned")
        self.assertEqual(result["execution_boundary"]["execution_status"], "authorized_not_executed")
        self.assertEqual(result["execution_boundary"]["evidence_class"], "unknown")
        self.assertTrue(any("no check was executed" in item for item in result["limitations"]))

    def test_unknown_metric_reference_is_rejected(self) -> None:
        invalid = copy.deepcopy(self.input_model)
        invalid["scenarios"][0]["metric_ids"].append("undeclared-metric")
        with self.assertRaisesRegex(ValueError, "unknown metrics"):
            plan(invalid)


if __name__ == "__main__":
    unittest.main()
