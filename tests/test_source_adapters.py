"""Tests for broader read-only source adapters and static classification."""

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

from classify_source_architecture import classify  # noqa: E402
from discover_source_inventory import discover  # noqa: E402
from validate_contract import validate  # noqa: E402


class SourceAdapterTests(unittest.TestCase):
    def test_fixture_inventory_preserves_existing_evidence_and_excludes_secret(self) -> None:
        inventory = discover(str(REPO_ROOT / "tests/fixtures/source-discovery"), revision="fixture-rev-001")
        paths = {item["path"] for item in inventory["files"]}
        self.assertIn("package.json", paths)
        self.assertIn("Dockerfile", paths)
        self.assertNotIn(".env", paths)
        self.assertTrue(any(item["reason"] == "sensitive_filename" for item in inventory["excluded_paths"]))
        self.assertTrue(any(item["ecosystem"] == "npm" and item["name"] == "express" for item in inventory["dependencies"]))

    def test_manifest_matrix_is_classified_and_parsed_read_only(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "pom.xml").write_text("<project><dependencies><dependency><groupId>org.example</groupId><artifactId>core</artifactId><version>1.2.3</version></dependency></dependencies></project>", encoding="utf-8")
            (root / "service.csproj").write_text('<Project><ItemGroup><PackageReference Include="Example.Core" Version="2.0.0" /></ItemGroup></Project>', encoding="utf-8")
            (root / "build.gradle").write_text("implementation 'org.example:worker:3.0.0'", encoding="utf-8")
            (root / "infra/main.tf").parent.mkdir(parents=True)
            (root / "infra/main.tf").write_text('resource "aws_lambda_function" "worker" {}', encoding="utf-8")
            (root / ".github/workflows/ci.yml").parent.mkdir(parents=True)
            (root / ".github/workflows/ci.yml").write_text("name: CI", encoding="utf-8")
            inventory = discover(str(root), revision="adapter-fixture-001")
            self.assertTrue(any(item["ecosystem"] == "maven" for item in inventory["dependencies"]))
            self.assertTrue(any(item["ecosystem"] == "nuget" for item in inventory["dependencies"]))
            self.assertTrue(any(item["ecosystem"] == "gradle" for item in inventory["dependencies"]))
            kinds = {item["kind"] for item in inventory["files"]}
            self.assertIn("deployment_configuration", kinds)
            self.assertIn("ci_configuration", kinds)

    def test_source_classification_is_a_bounded_l1_contract(self) -> None:
        result = classify(str(REPO_ROOT / "tests/fixtures/source-discovery"), revision="fixture-rev-001")
        self.assertEqual(result["maturity_level"], "L1")
        self.assertEqual(len(result["classifications"]), 8)
        self.assertTrue(any(item["evidence_class"] == "inferred" for item in result["classifications"]))
        self.assertTrue(any("not a complete semantic architecture parser" in item for item in result["limitations"]))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "classification.json"
            path.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
            report = validate(SCHEMA_DIR / "architecture-classification.schema.json", path)
            self.assertTrue(report["valid"], report)


if __name__ == "__main__":
    unittest.main()
