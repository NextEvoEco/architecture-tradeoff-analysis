#!/usr/bin/env python3
"""Normalize a versioned ATA questionnaire and a plain-text answer file.

The normalizer is intentionally structural. It preserves the user's answer,
extracts only an exact yes/no/unknown choice when the canonical question is a
choice question, and never invents workload, cost, or runtime values.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable


FIELD_PATTERN = re.compile(
    r"^(?P<key>Questionnaire ID|Questionnaire version|Answer source|"
    r"Category|Question|Purpose|Answer type|Required follow-up(?: when.+)?|"
    r"Output fields|Completion condition|Original answer|Status):\s*(?P<value>.*)$",
    re.IGNORECASE,
)
SECTION_PATTERN = re.compile(r"^##\s+(?P<id>\S+)\s*$")
CHOICE_PATTERN = re.compile(r"^\s*(?P<choice>yes|no|unknown)(?:\b|\s|[.,;:!])", re.IGNORECASE)
VALID_STATUSES = {"answered", "unknown", "needs_clarification", "proposed_extension"}
VALID_SOURCES = {"conversation", "file", "document", "inferred", "human_review"}


class ParseError(ValueError):
    """Raised when a questionnaire or answer file violates the text contract."""


@dataclass
class Question:
    question_id: str
    line: int
    category: str = ""
    question: str = ""
    purpose: str = ""
    answer_type: str = ""
    follow_ups: list[str] = field(default_factory=list)
    output_fields: list[str] = field(default_factory=list)
    completion_condition: str = ""


@dataclass
class Answer:
    question_id: str
    line: int
    original_answer: str
    status: str


def _relative_display(path: str) -> str:
    """Keep a stable, human-readable path without requiring an absolute path."""

    return Path(path).as_posix()


def _split_metadata_and_sections(text: str) -> tuple[dict[str, str], list[tuple[str, int, list[str]]]]:
    lines = text.splitlines()
    metadata: dict[str, str] = {}
    sections: list[tuple[str, int, list[str]]] = []
    current_id: str | None = None
    current_line = 0
    current_lines: list[str] = []

    def finish_section() -> None:
        nonlocal current_id, current_lines
        if current_id is not None:
            sections.append((current_id, current_line, current_lines))
        current_id = None
        current_lines = []

    for number, line in enumerate(lines, start=1):
        match = SECTION_PATTERN.match(line)
        if match:
            finish_section()
            current_id = match.group("id")
            current_line = number
            continue

        if current_id is None:
            field_match = FIELD_PATTERN.match(line)
            if field_match and field_match.group("value"):
                metadata[field_match.group("key").strip().lower()] = field_match.group("value").strip().strip("`")
        else:
            current_lines.append(line)

    finish_section()
    return metadata, sections


def _field_blocks(lines: Iterable[str]) -> dict[str, list[str]]:
    blocks: dict[str, list[str]] = {}
    current_key: str | None = None
    for raw_line in lines:
        line = raw_line.rstrip()
        match = FIELD_PATTERN.match(line)
        if match:
            current_key = match.group("key").strip().lower()
            blocks.setdefault(current_key, [])
            value = match.group("value").strip()
            if value:
                blocks[current_key].append(value)
            continue
        if current_key is not None:
            blocks[current_key].append(line)
    return blocks


def _clean_text(lines: Iterable[str]) -> str:
    return re.sub(r"\s+", " ", " ".join(line.strip() for line in lines if line.strip())).strip()


def _clean_bullets(lines: Iterable[str]) -> list[str]:
    values: list[str] = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        values.append(re.sub(r"^[-*+]\s+", "", stripped))
    return values


def parse_questionnaire(path: str) -> tuple[dict[str, str], list[Question]]:
    text = Path(path).read_text(encoding="utf-8")
    metadata, sections = _split_metadata_and_sections(text)
    questionnaire_id = metadata.get("questionnaire id", "")
    questionnaire_version = metadata.get("questionnaire version", "")
    if not questionnaire_id or not questionnaire_version:
        raise ParseError(f"{path}: Questionnaire ID and Questionnaire version are required")

    questions: list[Question] = []
    seen: set[str] = set()
    for question_id, line, section_lines in sections:
        if question_id in seen:
            raise ParseError(f"{path}:{line}: duplicate question ID {question_id}")
        seen.add(question_id)
        blocks = _field_blocks(section_lines)
        follow_up_lines: list[str] = []
        for key, values in blocks.items():
            if key.startswith("required follow-up"):
                follow_up_lines.extend(values)
        questions.append(
            Question(
                question_id=question_id,
                line=line,
                category=_clean_text(blocks.get("category", [])),
                question=_clean_text(blocks.get("question", [])),
                purpose=_clean_text(blocks.get("purpose", [])),
                answer_type=_clean_text(blocks.get("answer type", [])),
                follow_ups=_clean_bullets(follow_up_lines),
                output_fields=_clean_bullets(blocks.get("output fields", [])),
                completion_condition=_clean_text(blocks.get("completion condition", [])),
            )
        )
    if not questions:
        raise ParseError(f"{path}: no question sections found")
    return {
        "questionnaire_id": questionnaire_id,
        "questionnaire_version": questionnaire_version,
    }, questions


def parse_answers(path: str) -> tuple[dict[str, str], list[Answer]]:
    text = Path(path).read_text(encoding="utf-8")
    metadata, sections = _split_metadata_and_sections(text)
    source = metadata.get("answer source", "file").strip().strip("`").lower()
    if source not in VALID_SOURCES:
        raise ParseError(f"{path}: unsupported Answer source {source!r}")

    answers: list[Answer] = []
    seen: set[str] = set()
    for question_id, line, section_lines in sections:
        if question_id in seen:
            raise ParseError(f"{path}:{line}: duplicate answer for {question_id}")
        seen.add(question_id)
        blocks = _field_blocks(section_lines)
        original = _clean_text(blocks.get("original answer", []))
        status = _clean_text(blocks.get("status", [])).strip("`").lower()
        if not original and status != "unknown":
            raise ParseError(f"{path}:{line}: Original answer is required unless Status is unknown")
        if status not in VALID_STATUSES:
            raise ParseError(f"{path}:{line}: unsupported Status {status!r}")
        answers.append(Answer(question_id=question_id, line=line, original_answer=original, status=status))

    return {
        "questionnaire_id": metadata.get("questionnaire id", ""),
        "questionnaire_version": metadata.get("questionnaire version", ""),
        "answer_source": source,
    }, answers


def _choice_or_text(question: Question, original_answer: str, status: str) -> Any:
    if status == "unknown":
        return "unknown"
    normalized = re.sub(r"\s+", " ", original_answer).strip()
    if "choice" in question.answer_type.lower():
        match = CHOICE_PATTERN.match(normalized)
        if match:
            return match.group("choice").lower()
    return normalized


def _clarification_text(question: Question) -> str:
    parts = [f"Clarify {question.question_id}: {question.question}"]
    if question.follow_ups:
        parts.append("Required follow-up: " + "; ".join(question.follow_ups))
    return " ".join(parts)


def normalize(
    questionnaire_path: str,
    answers_path: str,
) -> dict[str, Any]:
    questionnaire_meta, questions = parse_questionnaire(questionnaire_path)
    answer_meta, supplied_answers = parse_answers(answers_path)
    if answer_meta.get("questionnaire_id") and answer_meta["questionnaire_id"] != questionnaire_meta["questionnaire_id"]:
        raise ParseError(
            f"{answers_path}: questionnaire ID {answer_meta['questionnaire_id']!r} does not match "
            f"{questionnaire_meta['questionnaire_id']!r}"
        )
    if answer_meta.get("questionnaire_version") and answer_meta["questionnaire_version"] != questionnaire_meta["questionnaire_version"]:
        raise ParseError(
            f"{answers_path}: questionnaire version {answer_meta['questionnaire_version']!r} does not match "
            f"{questionnaire_meta['questionnaire_version']!r}"
        )

    question_by_id = {question.question_id: question for question in questions}
    supplied_by_id = {answer.question_id: answer for answer in supplied_answers}
    unknown_ids = sorted(set(supplied_by_id) - set(question_by_id))
    if unknown_ids:
        raise ParseError(f"{answers_path}: answer IDs are not in the questionnaire: {', '.join(unknown_ids)}")

    answer_source = answer_meta["answer_source"]
    output_answers: list[dict[str, Any]] = []
    unknowns: list[str] = []
    clarifications: list[dict[str, str]] = []
    questionnaire_display = _relative_display(questionnaire_path)
    answers_display = _relative_display(answers_path)

    for question in questions:
        supplied = supplied_by_id.get(question.question_id)
        if supplied is None:
            original = ""
            status = "unknown"
            evidence_class = "unknown"
            answer_line = question.line
            unknowns.append(f"{question.question_id}: no answer was supplied")
        else:
            original = supplied.original_answer
            status = supplied.status
            evidence_class = "inferred" if answer_source == "inferred" else ("unknown" if status == "unknown" else "observed")
            answer_line = supplied.line
            if status == "unknown":
                unknowns.append(f"{question.question_id}: answer status is unknown")

        answer_record: dict[str, Any] = {
            "question_id": question.question_id,
            "original_answer": original,
            "normalized_value": _choice_or_text(question, original, status),
            "status": status,
            "answer_source": answer_source,
            "evidence_class": evidence_class,
            "source_references": [
                f"{answers_display}:{answer_line}",
                f"{questionnaire_display}:{question.line}",
            ],
        }
        if status in {"unknown", "needs_clarification"}:
            clarification_id = f"CLAR-{question.question_id}"
            answer_record["clarification_refs"] = [clarification_id]
            clarifications.append(
                {
                    "clarification_id": clarification_id,
                    "question_id": question.question_id,
                    "status": "open",
                    "text": _clarification_text(question),
                }
            )
        output_answers.append(answer_record)

    top_status = "normalized" if not unknowns and not clarifications else "incomplete"
    return {
        "status": top_status,
        "questionnaire_id": questionnaire_meta["questionnaire_id"],
        "questionnaire_version": questionnaire_meta["questionnaire_version"],
        "source_path": answers_display,
        "answers": output_answers,
        "unknowns": unknowns,
        "clarifications": clarifications,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--questionnaire", required=True, help="Path to the canonical Markdown questionnaire")
    parser.add_argument("--answers", required=True, help="Path to the Markdown answer file")
    parser.add_argument("--output", default="-", help="Output JSON path, or '-' for stdout")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = normalize(args.questionnaire, args.answers)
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
