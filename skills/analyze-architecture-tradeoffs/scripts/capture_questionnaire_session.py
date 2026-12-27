#!/usr/bin/env python3
"""Capture a reproducible questionnaire session from a file or conversation.

The session engine asks only the versioned canonical questions and applies a
small, deterministic interpretation boundary: choice questions accept an
exact leading ``yes``, ``no``, or ``unknown`` token; free-text answers are
whitespace-normalized but not semantically guessed. The resulting session
contains the original answer, normalized value, source references, ambiguity,
and clarification history, plus the same normalized driver artifact produced
by the file normalizer.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Mapping

from normalize_architecture_drivers import (
    CHOICE_PATTERN,
    ParseError,
    Question,
    _clean_text,
    _clarification_text,
    _choice_or_text,
    normalize,
    parse_answers,
    parse_questionnaire,
)


SESSION_VERSION = "1.0.0"
VALID_STATUSES = {"answered", "unknown", "needs_clarification", "proposed_extension"}
VALID_SOURCES = {"conversation", "file", "document", "inferred", "human_review"}


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _session_id(questionnaire_id: str, questionnaire_version: str) -> str:
    return f"QSESSION-{questionnaire_id}-{questionnaire_version}-{uuid.uuid4().hex[:12]}"


def _normalize_text(value: Any, field: str) -> str:
    if not isinstance(value, str):
        raise ParseError(f"{field} must be a string")
    return re.sub(r"\s+", " ", value).strip()


def _status(value: Any, original_answer: str, field: str) -> str:
    if value is None:
        return "answered" if original_answer else "unknown"
    result = _normalize_text(value, field).lower()
    if result not in VALID_STATUSES:
        raise ParseError(f"{field}: unsupported status {result!r}")
    if not original_answer and result == "answered":
        return "unknown"
    return result


def _source(value: Any, default: str) -> str:
    result = default if value is None else _normalize_text(value, "answer_source").lower()
    if result not in VALID_SOURCES:
        raise ParseError(f"unsupported answer source {result!r}")
    return result


def _references(value: Any, default: list[str], field: str) -> list[str]:
    if value is None:
        return default
    if not isinstance(value, list) or not all(isinstance(item, str) and item.strip() for item in value):
        raise ParseError(f"{field} must be an array of non-empty strings")
    return list(value)


def _history(value: Any, field: str) -> list[dict[str, Any]]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise ParseError(f"{field} must be an array")
    result: list[dict[str, Any]] = []
    for index, item in enumerate(value):
        if not isinstance(item, dict):
            raise ParseError(f"{field}[{index}] must be an object")
        question = _normalize_text(item.get("question", ""), f"{field}[{index}].question")
        answer = _normalize_text(item.get("answer", ""), f"{field}[{index}].answer")
        if not question or not answer:
            raise ParseError(f"{field}[{index}] requires question and answer")
        result.append({
            "question": question,
            "answer": answer,
            "status": _status(item.get("status"), answer, f"{field}[{index}].status"),
            "source_references": _references(item.get("source_references"), [], f"{field}[{index}].source_references"),
        })
    return result


def _controlled_interpretation(question: Question, original_answer: str, status: str) -> tuple[Any, list[str]]:
    if status == "unknown":
        return "unknown", ["answer_status_unknown"]
    normalized = _normalize_text(original_answer, f"{question.question_id}.original_answer")
    answer_type = question.answer_type.strip().lower()
    if answer_type.startswith("choice"):
        match = CHOICE_PATTERN.match(normalized)
        if match:
            return match.group("choice").lower(), []
        return normalized, ["choice_not_recognized"]
    return _choice_or_text(question, normalized, status), []


def _clarification(question: Question, status: str, ambiguities: list[str]) -> dict[str, str]:
    text = _clarification_text(question)
    if ambiguities:
        text += " Interpretation note: " + ", ".join(ambiguities) + "."
    return {
        "clarification_id": f"CLAR-{question.question_id}",
        "question_id": question.question_id,
        "status": "open" if status in {"unknown", "needs_clarification"} else "deferred",
        "text": text,
    }


def _capture(
    questionnaire_path: str,
    records: Mapping[str, Mapping[str, Any]],
    *,
    answer_source: str,
    source_path: str,
    session_id: str | None = None,
    started_at: str | None = None,
    completed_at: str | None = None,
) -> dict[str, Any]:
    questionnaire_meta, questions = parse_questionnaire(questionnaire_path)
    source = _source(answer_source, answer_source)
    unknown_ids = sorted(set(records) - {question.question_id for question in questions})
    if unknown_ids:
        raise ParseError(f"answer IDs are not in the questionnaire: {', '.join(unknown_ids)}")

    questionnaire_display = Path(questionnaire_path).as_posix()
    source_display = Path(source_path).as_posix()
    output_answers: list[dict[str, Any]] = []
    unknowns: list[str] = []
    clarifications: list[dict[str, str]] = []

    for question in questions:
        supplied = records.get(question.question_id, {})
        if not isinstance(supplied, Mapping):
            raise ParseError(f"{question.question_id} answer record must be an object")
        original = _normalize_text(supplied.get("original_answer", ""), f"{question.question_id}.original_answer")
        answer_status = _status(supplied.get("status"), original, f"{question.question_id}.status")
        source_for_answer = _source(supplied.get("answer_source"), source)
        normalized_value, ambiguities = _controlled_interpretation(question, original, answer_status)
        if ambiguities and answer_status == "answered":
            answer_status = "needs_clarification"
        evidence_class = "inferred" if source_for_answer == "inferred" else ("unknown" if answer_status == "unknown" else "observed")
        answer_references = _references(
            supplied.get("source_references"),
            [f"{source_display}:{supplied.get('line', question.line)}", f"{questionnaire_display}:{question.line}"],
            f"{question.question_id}.source_references",
        )
        clarification_history = _history(supplied.get("clarification_history"), f"{question.question_id}.clarification_history")
        answer_record: dict[str, Any] = {
            "question_id": question.question_id,
            "canonical_question": question.question,
            "question_line": question.line,
            "original_answer": original,
            "normalized_value": normalized_value,
            "status": answer_status,
            "answer_source": source_for_answer,
            "evidence_class": evidence_class,
            "interpretation_method": "controlled_choice_or_text",
            "ambiguities": ambiguities,
            "clarification_history": clarification_history,
            "source_references": answer_references,
        }
        if answer_status in {"unknown", "needs_clarification", "proposed_extension"}:
            unknowns.append(
                f"{question.question_id}: "
                + ("answer status is unknown" if answer_status == "unknown" else "answer requires clarification")
            )
            clarification = _clarification(question, answer_status, ambiguities)
            answer_record["clarification_refs"] = [clarification["clarification_id"]]
            clarifications.append(clarification)
        output_answers.append(answer_record)

    top_status = "complete" if not unknowns and not clarifications else "incomplete"
    normalized_drivers = {
        "status": "normalized" if top_status == "complete" else "incomplete",
        "questionnaire_id": questionnaire_meta["questionnaire_id"],
        "questionnaire_version": questionnaire_meta["questionnaire_version"],
        "source_path": source_display,
        "answers": [
            {
                key: value
                for key, value in answer.items()
                if key in {"question_id", "original_answer", "normalized_value", "status", "answer_source", "evidence_class", "clarification_refs", "source_references"}
            }
            for answer in output_answers
        ],
        "unknowns": unknowns,
        "clarifications": clarifications,
    }
    return {
        "session_version": SESSION_VERSION,
        "session_id": session_id or _session_id(questionnaire_meta["questionnaire_id"], questionnaire_meta["questionnaire_version"]),
        "status": top_status,
        "questionnaire_id": questionnaire_meta["questionnaire_id"],
        "questionnaire_version": questionnaire_meta["questionnaire_version"],
        "answer_source": source,
        "started_at": started_at or _now(),
        "completed_at": completed_at or _now(),
        "questionnaire_path": questionnaire_display,
        "source_path": source_display,
        "answers": output_answers,
        "unknowns": unknowns,
        "clarifications": clarifications,
        "normalized_drivers": normalized_drivers,
    }


def capture_file_session(
    questionnaire_path: str,
    answers_path: str,
    *,
    session_id: str | None = None,
    started_at: str | None = None,
    completed_at: str | None = None,
) -> dict[str, Any]:
    answer_meta, supplied_answers = parse_answers(answers_path)
    records: dict[str, Mapping[str, Any]] = {}
    for answer in supplied_answers:
        records[answer.question_id] = {
            "original_answer": answer.original_answer,
            "status": answer.status,
            "line": answer.line,
        }
    result = _capture(
        questionnaire_path,
        records,
        answer_source=answer_meta["answer_source"],
        source_path=answers_path,
        session_id=session_id,
        started_at=started_at,
        completed_at=completed_at,
    )
    result["normalized_drivers"] = normalize(questionnaire_path, answers_path)
    return result


def capture_conversation_session(
    questionnaire_path: str,
    answers: Mapping[str, Mapping[str, Any]],
    *,
    session_id: str | None = None,
    source_path: str | None = None,
    started_at: str | None = None,
    completed_at: str | None = None,
) -> dict[str, Any]:
    return _capture(
        questionnaire_path,
        answers,
        answer_source="conversation",
        source_path=source_path or f"conversation:{session_id or 'pending'}",
        session_id=session_id,
        started_at=started_at,
        completed_at=completed_at,
    )


def interactive_answers(questionnaire_path: str, input_fn: Callable[[str], str] = input) -> dict[str, Mapping[str, Any]]:
    _, questions = parse_questionnaire(questionnaire_path)
    answers: dict[str, Mapping[str, Any]] = {}
    for question in questions:
        raw = input_fn(f"{question.question_id}: {question.question}\nAnswer (blank = unknown): ")
        value = _normalize_text(raw, f"{question.question_id}.original_answer")
        if not value:
            answers[question.question_id] = {"original_answer": "", "status": "unknown"}
            continue
        status = input_fn("Status [answered/needs_clarification] (default: answered): ").strip().lower() or "answered"
        answers[question.question_id] = {"original_answer": value, "status": status}
    return answers


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--questionnaire", required=True, help="Path to the canonical Markdown questionnaire")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--answers", help="Path to the Markdown answer file")
    source.add_argument("--interactive", action="store_true", help="Ask the canonical questions on stdin")
    parser.add_argument("--session-id", help="Stable caller-supplied session ID")
    parser.add_argument("--started-at", help="ISO-8601 session start timestamp")
    parser.add_argument("--completed-at", help="ISO-8601 session completion timestamp")
    parser.add_argument("--output", default="-", help="Output JSON path, or '-' for stdout")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.answers:
            result = capture_file_session(
                args.questionnaire,
                args.answers,
                session_id=args.session_id,
                started_at=args.started_at,
                completed_at=args.completed_at,
            )
        else:
            answers = interactive_answers(args.questionnaire)
            result = capture_conversation_session(
                args.questionnaire,
                answers,
                session_id=args.session_id,
                started_at=args.started_at,
                completed_at=args.completed_at,
            )
    except (OSError, ParseError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    rendered = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output == "-":
        sys.stdout.write(rendered)
    else:
        Path(args.output).write_text(rendered, encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
