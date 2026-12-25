"""Tests for the deterministic Human architecture decision recorder."""

from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = REPO_ROOT / "skills" / "analyze-architecture-tradeoffs" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

from record_architecture_decision import record_decision  # noqa: E402


RECOMMENDATION = REPO_ROOT / "examples" / "minimal-requirements-only" / "architecture-options.json"
DECISION_INPUT = REPO_ROOT / "examples" / "minimal-requirements-only" / "architecture-decision-input.json"
DECISION_OUTPUT = REPO_ROOT / "examples" / "minimal-requirements-only" / "architecture-decision.json"


class ArchitectureDecisionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.recommendation = json.loads(RECOMMENDATION.read_text(encoding="utf-8"))
        self.decision = {
            "decision_id": "ATA-DEC-nfr-core-1.0.0",
            "recommendation_id": self.recommendation["recommendation_id"],
            "questionnaire_id": self.recommendation["questionnaire_id"],
            "questionnaire_version": self.recommendation["questionnaire_version"],
            "status": "accepted",
            "selected_configuration_id": "event_driven_serverless",
            "decision_source": "human_review",
            "rationale": "The reviewer accepts the candidate for the next assessment stage.",
            "reviewer": "architecture-reviewer",
            "decided_at": "2026-12-25T00:00:00+08:00",
            "evidence_refs": ["examples/minimal-requirements-only/architecture-decision-input.json"],
        }

    def test_accepted_candidate_opens_later_stage_gate(self) -> None:
        result = record_decision(self.recommendation, self.decision)
        self.assertEqual(result["status"], "accepted")
        self.assertEqual(result["configuration_id"], "event_driven_serverless")
        self.assertEqual(result["target_configuration"]["configuration_id"], "event_driven_serverless")
        self.assertTrue(result["decision_gate"]["code_assessment_allowed"])
        self.assertTrue(result["decision_gate"]["runtime_validation_allowed"])

    def test_fixture_matches_deterministic_decision(self) -> None:
        decision = json.loads(DECISION_INPUT.read_text(encoding="utf-8"))
        expected = json.loads(DECISION_OUTPUT.read_text(encoding="utf-8"))
        self.assertEqual(record_decision(self.recommendation, decision), expected)

    def test_modified_decision_requires_and_preserves_target_configuration(self) -> None:
        decision = copy.deepcopy(self.decision)
        decision["status"] = "modified"
        decision["selected_configuration_id"] = "hybrid"
        decision["target_configuration"] = copy.deepcopy(
            next(option for option in self.recommendation["options"] if option["configuration_id"] == "hybrid")
        )
        decision["target_configuration"]["configuration_id"] = "hybrid-with-explicit-api-boundary"
        decision["target_configuration"]["name"] = "Hybrid with an explicit API boundary"
        result = record_decision(self.recommendation, decision)
        self.assertEqual(result["configuration_id"], "hybrid-with-explicit-api-boundary")
        self.assertEqual(result["selected_configuration_id"], "hybrid")
        self.assertTrue(result["decision_gate"]["code_assessment_allowed"])

    def test_non_accepting_decisions_remain_blocked(self) -> None:
        for status in ("proposed", "rejected", "deferred"):
            decision = copy.deepcopy(self.decision)
            decision["status"] = status
            result = record_decision(self.recommendation, decision)
            self.assertIsNone(result["configuration_id"])
            self.assertFalse(result["decision_gate"]["code_assessment_allowed"])
            self.assertFalse(result["decision_gate"]["runtime_validation_allowed"])

    def test_unknown_candidate_is_rejected(self) -> None:
        decision = copy.deepcopy(self.decision)
        decision["selected_configuration_id"] = "not-in-recommendation"
        with self.assertRaisesRegex(ValueError, "not present in recommendation"):
            record_decision(self.recommendation, decision)

    def test_modified_decision_without_target_is_rejected(self) -> None:
        decision = copy.deepcopy(self.decision)
        decision["status"] = "modified"
        with self.assertRaisesRegex(ValueError, "require target_configuration"):
            record_decision(self.recommendation, decision)


if __name__ == "__main__":
    unittest.main()
