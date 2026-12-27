"""Tests for dependency-free ATA JSON Schema instance validation."""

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

from validate_contract import validate  # noqa: E402
from plan_runtime_validation import plan  # noqa: E402
from propose_research_extensions import propose  # noqa: E402
from simulate_workload import simulate  # noqa: E402


class SchemaValidationTests(unittest.TestCase):
    def test_existing_artifacts_validate_with_local_refs(self) -> None:
        fixtures = [
            ("architecture-drivers.schema.json", "examples/minimal-requirements-only/architecture-drivers.json"),
            ("architecture-recommendation.schema.json", "examples/minimal-requirements-only/architecture-options.json"),
            ("architecture-decision.schema.json", "examples/minimal-requirements-only/architecture-decision.json"),
        ]
        for schema, instance in fixtures:
            with self.subTest(schema=schema):
                report = validate(SCHEMA_DIR / schema, REPO_ROOT / instance)
                self.assertTrue(report["valid"], report)

        generated = [
            ("simulation.schema.json", "tests/fixtures/simulation/input.json", simulate),
            ("runtime-validation-plan.schema.json", "tests/fixtures/runtime-validation/input.json", plan),
            ("research-extension.schema.json", "tests/fixtures/research-extensions/input.json", propose),
        ]
        with tempfile.TemporaryDirectory() as directory:
            for schema, fixture, producer in generated:
                with self.subTest(schema=schema):
                    input_model = json.loads((REPO_ROOT / fixture).read_text(encoding="utf-8"))
                    output_path = Path(directory) / schema
                    output_path.write_text(json.dumps(producer(input_model), ensure_ascii=False), encoding="utf-8")
                    report = validate(SCHEMA_DIR / schema, output_path)
                    self.assertTrue(report["valid"], report)

    def test_nested_ref_and_conditional_validation_are_enforced(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.json"
            value = json.loads((REPO_ROOT / "examples/minimal-requirements-only/architecture-decision.json").read_text(encoding="utf-8"))
            value["status"] = "accepted"
            value.pop("target_configuration")
            path.write_text(json.dumps(value), encoding="utf-8")
            report = validate(SCHEMA_DIR / "architecture-decision.schema.json", path)
            self.assertFalse(report["valid"])
            self.assertTrue(any("target_configuration" in issue["message"] for issue in report["issues"]))

    def test_unknown_properties_and_enum_values_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.json"
            value = {"status": "generated", "model_id": "x", "unexpected": True}
            path.write_text(json.dumps(value), encoding="utf-8")
            report = validate(SCHEMA_DIR / "resource-model.schema.json", path)
            self.assertFalse(report["valid"])
            messages = " ".join(issue["message"] for issue in report["issues"])
            self.assertIn("property is not allowed", messages)
            self.assertIn("missing required property", messages)

    def test_machine_validation_report_is_itself_a_valid_contract(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            invalid_path = Path(directory) / "invalid.json"
            invalid_path.write_text(json.dumps({"status": "bad"}), encoding="utf-8")
            report = validate(SCHEMA_DIR / "resource-model.schema.json", invalid_path)
            report_path = Path(directory) / "report.json"
            report_path.write_text(json.dumps(report, ensure_ascii=False), encoding="utf-8")
            report_contract = validate(SCHEMA_DIR / "validation-report.schema.json", report_path)
            self.assertTrue(report_contract["valid"], report_contract)
            self.assertFalse(report["valid"])


if __name__ == "__main__":
    unittest.main()
