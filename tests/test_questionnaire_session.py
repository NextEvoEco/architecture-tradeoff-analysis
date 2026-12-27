"""Tests for deterministic questionnaire session capture."""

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

from capture_questionnaire_session import (  # noqa: E402
    capture_conversation_session,
    capture_file_session,
    interactive_answers,
)
from normalize_architecture_drivers import normalize  # noqa: E402
from validate_contract import validate  # noqa: E402


QUESTIONNAIRE = REPO_ROOT / "questionnaires/nfr-core-v1.md"
ANSWERS = REPO_ROOT / "examples/minimal-requirements-only/answers.md"


class QuestionnaireSessionTests(unittest.TestCase):
    def test_file_session_matches_existing_normalized_driver_contract(self) -> None:
        session = capture_file_session(
            str(QUESTIONNAIRE),
            str(ANSWERS),
            session_id="QSESSION-FIXTURE-001",
            started_at="2026-12-27T00:00:00Z",
            completed_at="2026-12-27T00:00:01Z",
        )
        expected = normalize(str(QUESTIONNAIRE), str(ANSWERS))
        self.assertEqual(session["normalized_drivers"], expected)
        self.assertEqual([item["question_id"] for item in session["answers"]], [
            "NFR-PERF-001", "NFR-SCALE-001", "NFR-INTEGRATION-001", "NFR-AVAIL-001",
            "NFR-DATA-001", "NFR-SEC-001", "NFR-OPS-001", "NFR-COST-001",
        ])
        report = validate(SCHEMA_DIR / "questionnaire-session.schema.json", self._write_temp_json(session))
        self.assertTrue(report["valid"], report)

    def test_conversation_answers_are_controlled_and_traceable(self) -> None:
        answers = {
            "NFR-PERF-001": {"original_answer": "  p95 is 250 ms for the API  ", "status": "answered"},
            "NFR-SCALE-001": {"original_answer": "Maybe, depending on peak traffic", "status": "answered"},
            "NFR-INTEGRATION-001": {"original_answer": "unknown", "status": "unknown"},
        }
        session = capture_conversation_session(
            str(QUESTIONNAIRE),
            answers,
            session_id="QSESSION-CONVERSATION-001",
            started_at="2026-12-27T00:00:00Z",
            completed_at="2026-12-27T00:00:01Z",
        )
        scale = next(item for item in session["answers"] if item["question_id"] == "NFR-SCALE-001")
        self.assertEqual(scale["status"], "needs_clarification")
        self.assertEqual(scale["ambiguities"], ["choice_not_recognized"])
        self.assertEqual(scale["clarification_refs"], ["CLAR-NFR-SCALE-001"])
        self.assertEqual(session["answer_source"], "conversation")
        self.assertTrue(all(item["source_references"] for item in session["answers"]))
        self.assertEqual(len({item["question_id"] for item in session["answers"]}), 8)

    def test_unknown_ids_are_rejected_without_inventing_questions(self) -> None:
        with self.assertRaises(ValueError):
            capture_conversation_session(
                str(QUESTIONNAIRE),
                {"NFR-NOT-IN-BANK-001": {"original_answer": "yes"}},
                session_id="QSESSION-INVALID-001",
            )

    def test_interactive_capture_uses_canonical_order(self) -> None:
        responses = iter([
            "500 ms", "answered", "", "yes", "answered", "unknown", "unknown",
            "state is external", "answered", "regulated", "needs_clarification",
            "independent deploys", "answered", "10 dollars", "answered",
        ])
        answers = interactive_answers(str(QUESTIONNAIRE), lambda _prompt: next(responses))
        self.assertEqual(list(answers), [
            "NFR-PERF-001", "NFR-SCALE-001", "NFR-INTEGRATION-001", "NFR-AVAIL-001",
            "NFR-DATA-001", "NFR-SEC-001", "NFR-OPS-001", "NFR-COST-001",
        ])
        self.assertEqual(answers["NFR-AVAIL-001"]["status"], "unknown")

    @staticmethod
    def _write_temp_json(value: dict) -> Path:
        directory = tempfile.mkdtemp()
        path = Path(directory) / "session.json"
        path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
        return path


if __name__ == "__main__":
    unittest.main()
