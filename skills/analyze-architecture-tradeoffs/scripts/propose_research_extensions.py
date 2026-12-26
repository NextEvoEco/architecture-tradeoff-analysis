#!/usr/bin/env python3
"""Create deferred research proposals from unresolved architecture findings.

This helper is a contract and backlog generator, not a research executor. It
only transforms explicitly supplied unknown or conflicting findings into
deferred proposals. It does not infer a root cause, build a prototype, collect
empirical evidence, generalize results, rank architectures, or accept a target.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


RESEARCHABLE_STATUSES = {"unknown", "conflicting"}
EVIDENCE_CLASSES = {"observed", "inferred", "assumed", "calculated", "simulated", "measured", "unknown"}


def _load_json(path: str) -> dict[str, Any]:
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"unable to read research input: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError("research input must contain a JSON object")
    return value


def _string(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value


def _strings(value: Any, field: str, required: bool = True) -> list[str]:
    if not isinstance(value, list) or (required and not value) or not all(isinstance(item, str) and item.strip() for item in value):
        prefix = "non-empty " if required else ""
        raise ValueError(f"{field} must be a {prefix}array of non-empty strings")
    return list(value)


def _finding(raw: Any, field: str) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise ValueError(f"{field} must be an object")
    finding_id = _string(raw.get("finding_id"), f"{field}.finding_id")
    status = _string(raw.get("status"), f"{field}.status")
    if status not in RESEARCHABLE_STATUSES:
        raise ValueError(f"{field}.status must be unknown or conflicting")
    evidence_class = _string(raw.get("evidence_class"), f"{field}.evidence_class")
    if evidence_class not in EVIDENCE_CLASSES:
        raise ValueError(f"{field}.evidence_class is not a supported evidence class")
    candidate_explanations = _strings(raw.get("candidate_explanations"), f"{field}.candidate_explanations")
    variables = _strings(raw.get("variables"), f"{field}.variables")
    controls = _strings(raw.get("controls"), f"{field}.controls")
    metrics = _strings(raw.get("metrics"), f"{field}.metrics")
    return {
        "finding_id": finding_id,
        "status": status,
        "evidence_class": evidence_class,
        "phenomenon": _string(raw.get("phenomenon"), f"{field}.phenomenon"),
        "problem_statement": _string(raw.get("problem_statement"), f"{field}.problem_statement"),
        "research_question": _string(raw.get("research_question"), f"{field}.research_question"),
        "hypothesis": _string(raw.get("hypothesis"), f"{field}.hypothesis"),
        "candidate_explanations": candidate_explanations,
        "variables": variables,
        "controls": controls,
        "metrics": metrics,
        "source_references": _strings(raw.get("source_references"), f"{field}.source_references"),
    }


def propose(input_model: dict[str, Any]) -> dict[str, Any]:
    extension_id = _string(input_model.get("extension_id"), "extension_id")
    source_references = _strings(input_model.get("source_references"), "source_references")
    raw_findings = input_model.get("findings")
    if not isinstance(raw_findings, list) or not raw_findings:
        raise ValueError("findings must be a non-empty array")
    findings = [_finding(item, f"findings[{index}]") for index, item in enumerate(raw_findings)]
    seen: set[str] = set()
    proposals: list[dict[str, Any]] = []
    for finding in findings:
        finding_id = finding["finding_id"]
        if finding_id in seen:
            raise ValueError(f"duplicate finding_id: {finding_id}")
        seen.add(finding_id)
        proposal_id = f"{extension_id}-{finding_id}"
        proposals.append(
            {
                "proposal_id": proposal_id,
                "source_finding_id": finding_id,
                "phenomenon": finding["phenomenon"],
                "problem_statement": finding["problem_statement"],
                "research_question": finding["research_question"],
                "hypothesis": finding["hypothesis"],
                "candidate_explanations": finding["candidate_explanations"],
                "experiment": {
                    "method": "controlled comparative experiment; exact execution protocol requires Human review",
                    "variables": finding["variables"],
                    "controls": finding["controls"],
                    "metrics": finding["metrics"],
                    "authorization_required": True,
                    "execution_status": "deferred",
                    "evidence_class": "unknown",
                },
                "prototype_boundary": {
                    "allowed": False,
                    "reason": "Prototype execution is outside this deterministic contract and requires separate scope and explicit authorization.",
                },
                "generalization_boundary": [
                    "Do not generalize beyond the declared component, revision, environment, and workload.",
                    "Do not convert a future experiment result into a universal architecture rule without independent replication.",
                ],
                "status": "deferred",
                "evidence_class": "unknown",
                "source_references": sorted(set(source_references + finding["source_references"])),
                "limitations": [
                    "The source finding is unresolved; this proposal does not establish a root cause.",
                    "No prototype, experiment, measurement, empirical validation, or architecture decision was executed.",
                    f"The source finding evidence class is {finding['evidence_class']}; the proposal itself remains unknown.",
                ],
            }
        )
    return {
        "status": "deferred",
        "extension_id": extension_id,
        "maturity_level": "research",
        "decision_boundary": {
            "autonomous_architecture_decision_allowed": False,
            "prototype_execution_allowed": False,
            "empirical_result_status": "not_collected",
            "generalization_status": "not_attempted",
        },
        "proposals": proposals,
        "source_references": source_references,
        "limitations": [
            "This artifact is a deferred research backlog, not an executed research result.",
            "Unknown or conflicting findings are preserved as prompts and hypotheses supplied in the input; no root cause is inferred.",
            "Research proposals do not rank, accept, or autonomously create an architecture configuration.",
            "Execution, prototype work, empirical validation, and generalization require separate Human scope, authorization, and evidence capture.",
        ],
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Path to a research-extension input JSON object")
    parser.add_argument("--output", default="-", help="Output JSON path, or '-' for stdout")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = propose(_load_json(args.input))
    except ValueError as exc:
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
