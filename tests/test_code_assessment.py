"""Tests for the deterministic read-only L1 code assessment helper."""

from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = REPO_ROOT / "skills" / "analyze-architecture-tradeoffs" / "scripts"
FIXTURE = REPO_ROOT / "tests" / "fixtures" / "source-discovery"
DECISION = REPO_ROOT / "examples" / "minimal-requirements-only" / "architecture-decision.json"
sys.path.insert(0, str(SCRIPT_DIR))

from assess_code_architecture import assess  # noqa: E402


class CodeAssessmentTests(unittest.TestCase):
    def setUp(self) -> None:
        self.decision = json.loads(DECISION.read_text(encoding="utf-8"))

    def test_assessment_is_deterministic_and_read_only(self) -> None:
        first = assess(str(FIXTURE), self.decision, revision="fixture-rev-001")
        second = assess(str(FIXTURE), self.decision, revision="fixture-rev-001")
        self.assertEqual(first, second)
        self.assertEqual(first["status"], "generated")
        self.assertEqual(first["maturity_level"], "L1")
        self.assertEqual(first["target_decision"]["configuration_id"], "event_driven_serverless")
        self.assertFalse((FIXTURE / "code-assessment.json").exists())

    def test_all_dimensions_have_traceable_classifications_and_findings(self) -> None:
        result = assess(str(FIXTURE), self.decision, revision="fixture-rev-001")
        dimensions = {item["dimension"] for item in result["classifications"]}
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
        self.assertEqual(len(result["findings"]), 8)
        source_refs = {item["reference_id"] for item in result["source_references"]}
        for finding in result["findings"]:
            self.assertTrue(set(finding["source_references"]).issubset(source_refs))
            self.assertTrue(finding["source_references"])
            self.assertIn(finding["status"], {"implemented", "partially_implemented", "missing", "conflicting", "unknown"})
            self.assertNotIn(finding["evidence_class"], {"measured", "simulated", "calculated"})
        statuses = {finding["status"] for finding in result["findings"]}
        self.assertIn("partially_implemented", statuses)
        self.assertIn("conflicting", statuses)
        self.assertIn("missing", statuses)

    def test_line_ranges_and_revision_are_preserved(self) -> None:
        result = assess(str(FIXTURE), self.decision, revision="fixture-rev-001")
        line_refs = [item for item in result["source_references"] if item["line_start"] is not None]
        self.assertTrue(line_refs)
        self.assertTrue(all(item["repository_revision"] == "fixture-rev-001" for item in line_refs))
        self.assertTrue(any(item["path"] == "src/app.py" and item["line_start"] == 1 for item in line_refs))

    def test_non_accepting_decision_is_blocked(self) -> None:
        decision = copy.deepcopy(self.decision)
        decision["status"] = "deferred"
        decision["decision_gate"]["code_assessment_allowed"] = False
        with self.assertRaisesRegex(ValueError, "requires an accepted or modified Human decision"):
            assess(str(FIXTURE), decision, revision="fixture-rev-001")

    def test_unknown_revision_remains_unknown(self) -> None:
        result = assess(str(FIXTURE), self.decision)
        self.assertIsNone(result["repository"]["revision"])
        self.assertEqual(result["repository"]["revision_evidence_class"], "unknown")
        self.assertTrue(any("revision was not supplied" in item for item in result["limitations"]))


if __name__ == "__main__":
    unittest.main()
