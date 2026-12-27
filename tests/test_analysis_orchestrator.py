"""Tests for the deterministic ATA analysis orchestrator."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = REPO_ROOT / "schemas"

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

    def test_authorized_runtime_execution_is_optional_and_explicit(self) -> None:
        manifest_value = json.loads((REPO_ROOT / "tests/fixtures/orchestrator/combined-input.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as directory:
            sandbox = Path(directory) / "sandbox"
            sandbox.mkdir()
            execution_path = Path(directory) / "runtime-execution.json"
            probe_code = "import json; print('ATA_MEASUREMENT_JSON: ' + json.dumps({'metric_id': 'throughput', 'value': 20, 'unit': 'workload_units_per_second'}))"
            execution_path.write_text(json.dumps({
                "execution_id": "ATA-EXEC-ORCHESTRATOR-001",
                "sandbox_root": str(sandbox),
                "commands": [{
                    "command_id": "orchestrated-probe",
                    "scenario_id": "burst-api",
                    "argv": [sys.executable, "-c", probe_code],
                    "working_directory": str(sandbox),
                    "timeout_seconds": 10
                }],
                "authorization": {
                    "execution_authorized": True,
                    "authorization_references": ["tests/test_analysis_orchestrator.py:explicit-runtime-authorization"],
                    "modification_allowed": False
                }
            }), encoding="utf-8")
            manifest_value["architecture_drivers"]["questionnaire_path"] = str(REPO_ROOT / "questionnaires/nfr-core-v1.md")
            manifest_value["architecture_drivers"]["path"] = str(REPO_ROOT / "examples/minimal-requirements-only/answers.md")
            manifest_value["source_repository"]["path"] = str(REPO_ROOT / "tests/fixtures/source-discovery")
            manifest_value["accepted_architecture_decision"]["path"] = str(REPO_ROOT / "examples/minimal-requirements-only/architecture-decision-input.json")
            manifest_value["optional_evidence"] = [
                {"kind": item["kind"], "path": str(REPO_ROOT / "tests/fixtures" / item["path"].replace("../", "", 1))}
                for item in manifest_value["optional_evidence"]
            ]
            runtime_input = json.loads((REPO_ROOT / "tests/fixtures/runtime-validation/input.json").read_text(encoding="utf-8"))
            runtime_input["authorization"] = {
                "execution_authorized": True,
                "authorization_references": ["tests/test_analysis_orchestrator.py:explicit-runtime-authorization"],
            }
            runtime_input_path = Path(directory) / "runtime-validation-input.json"
            runtime_input_path.write_text(json.dumps(runtime_input), encoding="utf-8")
            for item in manifest_value["optional_evidence"]:
                if item["kind"] == "runtime_validation_input":
                    item["path"] = str(runtime_input_path)
            manifest_value["authorization"]["authorized_operations"] = ["execute_runtime_validation"]
            manifest_value["optional_evidence"].append({"kind": "runtime_execution_input", "path": str(execution_path)})
            manifest_path = Path(directory) / "combined-input.json"
            manifest_path.write_text(json.dumps(manifest_value), encoding="utf-8")
            output = run_analysis(manifest_path, Path(directory) / "analysis-output.json", run_id="ATA-RUN-TEST-RUNTIME")
            self.assertEqual(output["runtime_validation_report"]["status"], "partial")
            self.assertEqual(output["runtime_validation_report"]["runs"][0]["status"], "executed")
            report = validate(SCHEMA_DIR / "analysis-output.schema.json", Path(directory) / "analysis-output.json")
            self.assertTrue(report["valid"], report)


if __name__ == "__main__":
    unittest.main()
