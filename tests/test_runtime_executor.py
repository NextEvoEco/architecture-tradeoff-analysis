"""Tests for the explicitly authorized runtime executor."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = REPO_ROOT / "skills" / "analyze-architecture-tradeoffs" / "scripts"
SCHEMA_DIR = REPO_ROOT / "schemas"
sys.path.insert(0, str(SCRIPT_DIR))

from execute_runtime_validation import execute  # noqa: E402
from plan_runtime_validation import plan  # noqa: E402
from validate_contract import validate  # noqa: E402


class RuntimeExecutorTests(unittest.TestCase):
    def _planned_runtime(self) -> dict:
        value = json.loads((REPO_ROOT / "tests/fixtures/runtime-validation/input.json").read_text(encoding="utf-8"))
        value["authorization"] = {
            "execution_authorized": True,
            "authorization_references": ["tests/test_runtime_executor.py:explicit-fixture-authorization"],
        }
        return plan(value)

    @staticmethod
    def _command_payload() -> str:
        payload = [
            {"metric_id": "throughput", "value": 20, "unit": "workload_units_per_second"},
            {"metric_id": "p95_latency", "value": 100, "unit": "milliseconds"},
            {"metric_id": "error_rate", "value": 0.0, "unit": "ratio"},
        ]
        rendered = json.dumps(payload)
        return "import json; [print('ATA_MEASUREMENT_JSON: ' + json.dumps(item)) for item in json.loads(" + repr(rendered) + ")]"

    def test_explicit_authorized_execution_captures_measured_metrics_and_billing_separately(self) -> None:
        plan_model = self._planned_runtime()
        with tempfile.TemporaryDirectory() as directory:
            execution = {
                "execution_id": "ATA-EXEC-TEST-001",
                "sandbox_root": directory,
                "commands": [{
                    "command_id": "local-probe",
                    "scenario_id": "burst-api",
                    "argv": [sys.executable, "-c", self._command_payload()],
                    "working_directory": directory,
                    "timeout_seconds": 10,
                }],
                "authorization": {
                    "execution_authorized": True,
                    "authorization_references": ["tests/test_runtime_executor.py:explicit-fixture-authorization"],
                    "modification_allowed": False,
                },
                "billing_quantities": [{
                    "quantity_id": "fixture-request-count",
                    "name": "supplied request count",
                    "value": 60,
                    "unit": "requests",
                    "evidence_class": "observed",
                    "source_references": ["tests/test_runtime_executor.py:billing-fixture"],
                }],
            }
            report = execute(plan_model, execution, allow_execution=True)
            self.assertEqual(report["status"], "executed")
            self.assertEqual(report["acceptance_summary"]["status"], "passed")
            self.assertEqual(len(report["runs"]), 1)
            self.assertGreaterEqual(report["runs"][0]["duration_ms"], 0)
            self.assertEqual(len(report["runs"][0]["measured_metrics"]), 3)
            self.assertEqual(report["billing_quantities"][0]["quantity_class"], "billing")
            self.assertEqual(report["billing_quantities"][0]["evidence_class"], "observed")
            path = Path(directory) / "runtime-report.json"
            path.write_text(json.dumps(report, ensure_ascii=False), encoding="utf-8")
            contract = validate(SCHEMA_DIR / "runtime-validation-report.schema.json", path)
            self.assertTrue(contract["valid"], contract)
            input_path = Path(directory) / "runtime-input.json"
            input_path.write_text(json.dumps(execution, ensure_ascii=False), encoding="utf-8")
            input_contract = validate(SCHEMA_DIR / "runtime-execution-input.schema.json", input_path)
            self.assertTrue(input_contract["valid"], input_contract)

    def test_execution_requires_both_authorization_and_explicit_flag(self) -> None:
        plan_model = self._planned_runtime()
        with tempfile.TemporaryDirectory() as directory:
            execution = {
                "execution_id": "ATA-EXEC-TEST-002",
                "sandbox_root": directory,
                "commands": [{"command_id": "must-not-run", "scenario_id": "burst-api", "argv": [sys.executable, "-c", "raise SystemExit(9)"]}],
                "authorization": {
                    "execution_authorized": True,
                    "authorization_references": ["fixture:authorized"],
                    "modification_allowed": False,
                },
            }
            not_executed = execute(plan_model, execution, allow_execution=False)
            self.assertEqual(not_executed["status"], "not_executed")
            self.assertEqual(not_executed["runs"], [])
            execution["authorization"]["execution_authorized"] = False
            blocked = execute(plan_model, execution, allow_execution=True)
            self.assertEqual(blocked["status"], "blocked")
            self.assertEqual(blocked["runs"], [])

    def test_working_directory_must_be_inside_declared_sandbox(self) -> None:
        plan_model = self._planned_runtime()
        with tempfile.TemporaryDirectory() as directory:
            execution = {
                "execution_id": "ATA-EXEC-TEST-003",
                "sandbox_root": directory,
                "commands": [{"command_id": "outside", "scenario_id": "burst-api", "argv": [sys.executable, "-c", "print('no')"], "working_directory": str(Path(directory).parent)}],
                "authorization": {
                    "execution_authorized": True,
                    "authorization_references": ["fixture:authorized"],
                    "modification_allowed": False,
                },
            }
            with self.assertRaises(ValueError):
                execute(plan_model, execution, allow_execution=True)


if __name__ == "__main__":
    unittest.main()
