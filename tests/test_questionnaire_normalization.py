"""Tests for the deterministic Phase 1 questionnaire normalizer."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = REPO_ROOT / "skills" / "analyze-architecture-tradeoffs" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

from normalize_architecture_drivers import ParseError, normalize  # noqa: E402


QUESTIONNAIRE = REPO_ROOT / "questionnaires" / "nfr-core-v1.md"
ANSWERS = REPO_ROOT / "examples" / "minimal-requirements-only" / "answers.md"
EXPECTED = REPO_ROOT / "examples" / "minimal-requirements-only" / "architecture-drivers.json"


class QuestionnaireNormalizationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.original_cwd = Path.cwd()
        os.chdir(REPO_ROOT)

    def tearDown(self) -> None:
        os.chdir(self.original_cwd)

    def test_fixture_matches_normalized_output(self) -> None:
        actual = normalize(
            "questionnaires/nfr-core-v1.md",
            "examples/minimal-requirements-only/answers.md",
        )
        expected = json.loads(EXPECTED.read_text(encoding="utf-8"))
        self.assertEqual(actual, expected)
        self.assertEqual(actual["status"], "incomplete")
        self.assertEqual(
            [answer["question_id"] for answer in actual["answers"]],
            [
                "NFR-PERF-001",
                "NFR-SCALE-001",
                "NFR-INTEGRATION-001",
                "NFR-AVAIL-001",
                "NFR-DATA-001",
                "NFR-SEC-001",
                "NFR-OPS-001",
                "NFR-COST-001",
            ],
        )
        scale = actual["answers"][1]
        self.assertEqual(scale["normalized_value"], "yes")
        self.assertEqual(scale["evidence_class"], "observed")

    def test_missing_question_becomes_explicit_unknown(self) -> None:
        answer_text = """# Answers

Questionnaire ID: `nfr-core`
Questionnaire version: `1.0.0`
Answer source: `file`

## NFR-PERF-001

Original answer:
The API target is unknown.

Status: `unknown`
"""
        with tempfile.TemporaryDirectory() as temporary:
            answer_path = Path(temporary) / "answers.md"
            answer_path.write_text(answer_text, encoding="utf-8")
            result = normalize(str(QUESTIONNAIRE), str(answer_path))

        self.assertEqual(len(result["answers"]), 8)
        missing = result["answers"][1]
        self.assertEqual(missing["question_id"], "NFR-SCALE-001")
        self.assertEqual(missing["status"], "unknown")
        self.assertEqual(missing["evidence_class"], "unknown")
        self.assertTrue(any("no answer was supplied" in item for item in result["unknowns"]))

    def test_answer_id_not_in_questionnaire_is_rejected(self) -> None:
        answer_text = """# Answers

Questionnaire ID: `nfr-core`
Questionnaire version: `1.0.0`
Answer source: `file`

## NFR-UNKNOWN-001

Original answer:
Not applicable.

Status: `unknown`
"""
        with tempfile.TemporaryDirectory() as temporary:
            answer_path = Path(temporary) / "answers.md"
            answer_path.write_text(answer_text, encoding="utf-8")
            with self.assertRaises(ParseError):
                normalize(str(QUESTIONNAIRE), str(answer_path))

    def test_questionnaire_version_mismatch_is_rejected(self) -> None:
        answer_text = """# Answers

Questionnaire ID: `nfr-core`
Questionnaire version: `9.9.9`
Answer source: `file`
"""
        with tempfile.TemporaryDirectory() as temporary:
            answer_path = Path(temporary) / "answers.md"
            answer_path.write_text(answer_text, encoding="utf-8")
            with self.assertRaises(ParseError):
                normalize(str(QUESTIONNAIRE), str(answer_path))


if __name__ == "__main__":
    unittest.main()
