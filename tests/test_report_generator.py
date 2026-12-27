"""Tests for provider-neutral report generation."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = REPO_ROOT / "schemas"
SCRIPT_DIR = REPO_ROOT / "skills" / "analyze-architecture-tradeoffs" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

from generate_analysis_report import generate  # noqa: E402
from run_architecture_analysis import run_analysis  # noqa: E402
from validate_contract import validate  # noqa: E402


class ReportGeneratorTests(unittest.TestCase):
    def test_requirements_only_report_contains_decision_boundary_and_projections(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            analysis_path = Path(directory) / "analysis-output.json"
            report_dir = Path(directory) / "report"
            analysis = run_analysis(REPO_ROOT / "examples/minimal-requirements-only/input-manifest.json", analysis_path, run_id="ATA-RUN-REPORT-001")
            manifest = generate(analysis, report_dir)
            self.assertEqual(manifest["status"], "generated")
            self.assertTrue((report_dir / "analysis-summary.md").is_file())
            self.assertTrue((report_dir / "architecture-options.csv").is_file())
            summary = (report_dir / "analysis-summary.md").read_text(encoding="utf-8")
            self.assertIn("universal architecture score or ranking", summary)
            self.assertIn("Human decision", summary)
            self.assertIn("blocked_by_decision", summary)
            manifest_path = report_dir / "report-manifest.json"
            manifest_path.write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
            report = validate(SCHEMA_DIR / "report-manifest.schema.json", manifest_path)
            self.assertTrue(report["valid"], report)

    def test_combined_report_preserves_findings_and_measured_runtime_projection(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output_path = Path(directory) / "analysis-output.json"
            analysis = run_analysis(REPO_ROOT / "tests/fixtures/orchestrator/combined-input.json", output_path, run_id="ATA-RUN-REPORT-002")
            analysis["runtime_validation_report"] = {
                "status": "executed",
                "report_id": "ATA-REPORT-fixture",
                "plan_id": "ATA-PLAN-fixture",
                "maturity_level": "L4",
                "authorization": {
                    "execution_requested": True,
                    "execution_authorized": True,
                    "authorization_references": ["fixture:authorization"],
                    "modification_allowed": False,
                    "evidence_class": "observed",
                },
                "environment": None,
                "runs": [],
                "metric_results": [{
                    "criterion_id": "throughput-min",
                    "metric_id": "throughput",
                    "operator": ">=",
                    "threshold": {"value": 18, "unit": "workload_units_per_second"},
                    "measured_value": 20,
                    "measured_unit": "workload_units_per_second",
                    "status": "passed",
                    "evidence_class": "measured",
                    "source_references": ["fixture:metric"],
                    "limitations": [],
                }],
                "billing_quantities": [],
                "acceptance_summary": {"status": "passed", "passed_count": 1, "failed_count": 0, "unknown_count": 0},
                "source_references": ["fixture:runtime"],
                "limitations": [],
            }
            analysis["research_execution_report"] = {
                "status": "executed",
                "observations": [{
                    "metric_id": "replicated-value",
                    "value": 3,
                    "unit": "units",
                    "replication_ids": ["ATA-REPL-1"],
                    "evidence_class": "measured",
                    "source_references": ["fixture:research"],
                }],
            }
            report_dir = Path(directory) / "report"
            manifest = generate(analysis, report_dir)
            self.assertIn("runtime-metrics", {item["artifact_id"] for item in manifest["files"]})
            self.assertIn("research-observations", {item["artifact_id"] for item in manifest["files"]})
            findings_csv = (report_dir / "findings.csv").read_text(encoding="utf-8")
            self.assertIn("finding_id", findings_csv.splitlines()[0])
            evidence = (report_dir / "evidence-register.md").read_text(encoding="utf-8")
            self.assertIn("measured", evidence)
            self.assertIn("finding:", evidence)
            self.assertIn("research:replicated-value", evidence)
            self.assertNotIn("rank 1", evidence.lower())


if __name__ == "__main__":
    unittest.main()
