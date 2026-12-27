"""Tests for research replication boundaries and the product audit."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = REPO_ROOT / "schemas"
SCRIPT_DIR = REPO_ROOT / "skills" / "analyze-architecture-tradeoffs" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

from audit_ata_product import audit  # noqa: E402
from execute_research_protocol import execute  # noqa: E402
from validate_contract import validate  # noqa: E402


class ResearchAndAuditTests(unittest.TestCase):
    def test_authorized_research_replication_preserves_non_generalization_boundary(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            input_model = {
                "research_id": "ATA-RESEARCH-EXEC-001",
                "extension_id": "ATA-RESEARCH-fixture",
                "proposal_id": "ATA-RESEARCH-fixture-finding-scale-out-unknown",
                "sandbox_root": directory,
                "replication_count": 3,
                "command": {
                    "argv": [sys.executable, "-c", "import json; print('ATA_MEASUREMENT_JSON: ' + json.dumps({'metric_id': 'scale_out_time', 'value': 12, 'unit': 'seconds'}))"],
                    "working_directory": directory,
                    "timeout_seconds": 10,
                },
                "controls": ["same revision", "same workload", "same sandbox"],
                "authorization": {
                    "execution_authorized": True,
                    "authorization_references": ["tests/test_research_and_audit.py:explicit-research-authorization"],
                    "modification_allowed": False,
                },
            }
            report = execute(input_model, allow_execution=True)
            self.assertEqual(report["status"], "executed")
            self.assertEqual(report["replication_plan"]["completed_count"], 3)
            self.assertEqual(len(report["observations"]), 1)
            self.assertFalse(report["decision_boundary"]["autonomous_architecture_decision_allowed"])
            self.assertEqual(report["decision_boundary"]["generalization_status"], "not_attempted")
            path = Path(directory) / "research-report.json"
            path.write_text(json.dumps(report, ensure_ascii=False), encoding="utf-8")
            contract = validate(SCHEMA_DIR / "research-execution-report.schema.json", path)
            self.assertTrue(contract["valid"], contract)
            input_path = Path(directory) / "research-input.json"
            input_path.write_text(json.dumps(input_model, ensure_ascii=False), encoding="utf-8")
            input_contract = validate(SCHEMA_DIR / "research-execution-input.schema.json", input_path)
            self.assertTrue(input_contract["valid"], input_contract)

    def test_research_execution_without_explicit_permission_does_not_start(self) -> None:
        input_model = {
            "research_id": "ATA-RESEARCH-EXEC-002",
            "extension_id": "extension",
            "proposal_id": "proposal",
            "sandbox_root": ".",
            "replication_count": 1,
            "command": {"argv": [sys.executable, "-c", "raise SystemExit(9)"]},
            "authorization": {"execution_authorized": True, "authorization_references": ["fixture:auth"], "modification_allowed": False},
        }
        report = execute(input_model, allow_execution=False)
        self.assertEqual(report["status"], "not_executed")
        self.assertEqual(report["replications"], [])

    def test_product_audit_passes_local_contracts(self) -> None:
        report = audit(str(REPO_ROOT))
        self.assertEqual(report["status"], "passed", report)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "audit.json"
            path.write_text(json.dumps(report, ensure_ascii=False), encoding="utf-8")
            contract = validate(SCHEMA_DIR / "product-audit-report.schema.json", path)
            self.assertTrue(contract["valid"], contract)


if __name__ == "__main__":
    unittest.main()
