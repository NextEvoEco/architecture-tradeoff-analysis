"""Tests for the deterministic ATA analysis orchestrator."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from test_schema_validation import REPO_ROOT, SCHEMA_DIR

import sys

SCRIPT_DIR = REPO_ROOT / "skills" / "analyze-architecture-tradeoffs" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

from run_architecture_analysis import run_analysis  # noqa: E402
from validate_contract import validate  # noqa: E402


class AnalysisOrchestratorTests(unittest.TestCase):
    def test_requirements_only_pipeline_stops_at_human_gate(self) -> None:
        manifest = REPO_ROOT / "examples/minimal-requirements-only/input-manifest.json"
        with tempfile.TemporaryDirectory() as directory:
            output_path = Path(directory) / "analysis-output.json"
            output = run_analysis(manifest, output_path, run_id="ATA-RUN-TEST-REQUIREMENTS")
            self.assertEqual(output["run_metadata"]["analysis_mode"], "requirements_only")
            self.assertEqual(output["run_metadata"]["maturity_level"], "L1")
            self.assertEqual(output["architecture_decision"]["status"], "proposed")
            self.assertEqual(output["code_assessment"]["status"], "not_requested")
            self.assertEqual(output["runtime_validation"]["status"], "blocked_by_decision")
            report = validate(SCHEMA_DIR / "analysis-output.schema.json", output_path)
            self.assertTrue(report["valid"], report)

    def test_combined_pipeline_runs_unlocked_static_and_declared_stages(self) -> None:
        manifest = REPO_ROOT / "tests/fixtures/orchestrator/combined-input.json"
        with tempfile.TemporaryDirectory() as directory:
            output_path = Path(directory) / "analysis-output.json"
            output = run_analysis(manifest, output_path, run_id="ATA-RUN-TEST-COMBINED")
            self.assertEqual(output["run_metadata"]["analysis_mode"], "combined")
            self.assertEqual(output["run_metadata"]["maturity_level"], "L3")
            self.assertEqual(output["architecture_decision"]["status"], "accepted")
            self.assertEqual(output["code_assessment"]["status"], "generated")
            self.assertEqual(output["architecture_classification"]["maturity_level"], "L1")
            self.assertEqual(output["runtime_validation"]["status"], "planned")
            self.assertIn("simulation", output)
            self.assertIn("research_extension", output)
            self.assertTrue(output["resource_profiles"])
            self.assertTrue(output["findings"])
            report = validate(SCHEMA_DIR / "analysis-output.schema.json", output_path)
            self.assertTrue(report["valid"], report)

    def test_invalid_manifest_is_rejected_before_pipeline_execution(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.json"
            path.write_text(json.dumps({"analysis_scope": {"question": "x"}, "authorization": {"read_only": True}}), encoding="utf-8")
            with self.assertRaises(ValueError):
                run_analysis(path, Path(directory) / "output.json", run_id="ATA-RUN-TEST-INVALID")


if __name__ == "__main__":
    unittest.main()
