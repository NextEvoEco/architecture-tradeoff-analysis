"""Tests for deterministic read-only source discovery."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = REPO_ROOT / "skills" / "analyze-architecture-tradeoffs" / "scripts"
FIXTURE = REPO_ROOT / "tests" / "fixtures" / "source-discovery"
sys.path.insert(0, str(SCRIPT_DIR))

from discover_source_inventory import discover  # noqa: E402


class SourceDiscoveryTests(unittest.TestCase):
    def test_inventory_is_deterministic_and_read_only(self) -> None:
        first = discover(str(FIXTURE), revision="fixture-rev-001")
        second = discover(str(FIXTURE), revision="fixture-rev-001")
        self.assertEqual(first, second)
        self.assertEqual(first["status"], "completed")
        self.assertEqual(first["repository"]["revision"], "fixture-rev-001")
        self.assertTrue(all(item["file_id"].startswith("FILE-") for item in first["files"]))
        self.assertFalse((FIXTURE / "architecture-inventory.json").exists())

    def test_discovers_dependencies_and_configurations_without_reading_secrets(self) -> None:
        result = discover(str(FIXTURE), revision="fixture-rev-001")
        paths = {item["path"] for item in result["files"]}
        self.assertIn("src/app.py", paths)
        self.assertIn("package.json", paths)
        self.assertIn("config/app.yaml", paths)
        self.assertIn("Dockerfile", paths)
        self.assertNotIn(".env", paths)
        self.assertIn({"path": ".env", "reason": "sensitive_filename"}, result["excluded_paths"])
        dependencies = {(item["ecosystem"], item["name"], item["declared_version"]) for item in result["dependencies"]}
        self.assertIn(("npm", "express", "^4.18.0"), dependencies)
        self.assertIn(("npm", "pytest-runner", "^2.0.0"), dependencies)
        configuration_paths = {item["path"] for item in result["configurations"]}
        self.assertEqual(configuration_paths, {"Dockerfile", "config/app.yaml", "package.json"})

    def test_scope_exclusion_is_explicit(self) -> None:
        result = discover(str(FIXTURE), revision="fixture-rev-001", exclude_paths=["config"])
        self.assertNotIn("config/app.yaml", {item["path"] for item in result["files"]})
        self.assertIn({"path": "config", "reason": "scope_exclusion"}, result["excluded_paths"])

    def test_unknown_revision_is_not_invented(self) -> None:
        result = discover(str(FIXTURE))
        self.assertIsNone(result["repository"]["revision"])
        self.assertEqual(result["repository"]["revision_evidence_class"], "unknown")


if __name__ == "__main__":
    unittest.main()
