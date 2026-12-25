#!/usr/bin/env python3
"""Record a Human architecture decision against a recommendation artifact.

The helper is deliberately deterministic. It verifies that the selected
configuration came from the recommendation, preserves the selected option as
the target for an accepted decision, and requires an explicit target
configuration for a modified decision. It never changes the recommendation or
an analyzed repository.
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path
from typing import Any


DECISION_STATUSES = {"proposed", "accepted", "modified", "rejected", "deferred"}
UNLOCKING_STATUSES = {"accepted", "modified"}


def _required_string(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value


def _load_json(path: str, label: str) -> dict[str, Any]:
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"unable to read {label}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{label} must contain a JSON object")
    return value


def record_decision(recommendation: dict[str, Any], decision: dict[str, Any]) -> dict[str, Any]:
    recommendation_id = _required_string(recommendation.get("recommendation_id"), "recommendation.recommendation_id")
    questionnaire_id = _required_string(recommendation.get("questionnaire_id"), "recommendation.questionnaire_id")
    questionnaire_version = _required_string(
        recommendation.get("questionnaire_version"), "recommendation.questionnaire_version"
    )
    options = recommendation.get("options")
    if not isinstance(options, list) or not options:
        raise ValueError("recommendation.options must be a non-empty array")
    option_by_id: dict[str, dict[str, Any]] = {}
    for option in options:
        if not isinstance(option, dict):
            raise ValueError("every recommendation option must be an object")
        option_id = _required_string(option.get("configuration_id"), "option.configuration_id")
        if option_id in option_by_id:
            raise ValueError(f"recommendation contains duplicate configuration_id: {option_id}")
        option_by_id[option_id] = option

    decision_id = _required_string(decision.get("decision_id"), "decision.decision_id")
    status = _required_string(decision.get("status"), "decision.status")
    if status not in DECISION_STATUSES:
        raise ValueError(f"decision.status must be one of: {', '.join(sorted(DECISION_STATUSES))}")
    selected_id = _required_string(
        decision.get("selected_configuration_id"), "decision.selected_configuration_id"
    )
    if selected_id not in option_by_id:
        raise ValueError(f"selected configuration is not present in recommendation: {selected_id}")

    if decision.get("recommendation_id", recommendation_id) != recommendation_id:
        raise ValueError("decision.recommendation_id does not match the recommendation")
    if decision.get("questionnaire_id", questionnaire_id) != questionnaire_id:
        raise ValueError("decision.questionnaire_id does not match the recommendation")
    if decision.get("questionnaire_version", questionnaire_version) != questionnaire_version:
        raise ValueError("decision.questionnaire_version does not match the recommendation")

    decision_source = decision.get("decision_source", "human_review")
    if decision_source != "human_review":
        raise ValueError("decision.decision_source must be human_review")
    rationale = _required_string(decision.get("rationale"), "decision.rationale")
    reviewer = _required_string(decision.get("reviewer"), "decision.reviewer")
    decided_at = _required_string(decision.get("decided_at"), "decision.decided_at")
    evidence_refs = decision.get("evidence_refs", [])
    if not isinstance(evidence_refs, list) or not all(isinstance(ref, str) and ref.strip() for ref in evidence_refs):
        raise ValueError("decision.evidence_refs must be an array of non-empty strings")

    target_configuration: dict[str, Any] | None = None
    configuration_id: str | None = None
    if status == "accepted":
        target_configuration = copy.deepcopy(option_by_id[selected_id])
        configuration_id = selected_id
    elif status == "modified":
        supplied_target = decision.get("target_configuration")
        if not isinstance(supplied_target, dict):
            raise ValueError("modified decisions require target_configuration")
        target_configuration = copy.deepcopy(supplied_target)
        configuration_id = _required_string(
            target_configuration.get("configuration_id"),
            "decision.target_configuration.configuration_id",
        )
        for field in ("name", "dimensions", "evidence_refs", "status"):
            if field not in target_configuration:
                raise ValueError(f"target_configuration must include {field}")
    elif decision.get("target_configuration") is not None:
        raise ValueError(f"{status} decisions cannot supply target_configuration")

    opens_later_stages = status in UNLOCKING_STATUSES and target_configuration is not None
    result = {
        "decision_id": decision_id,
        "recommendation_id": recommendation_id,
        "questionnaire_id": questionnaire_id,
        "questionnaire_version": questionnaire_version,
        "status": status,
        "selected_configuration_id": selected_id,
        "configuration_id": configuration_id,
        "target_configuration": target_configuration,
        "decision_source": "human_review",
        "rationale": rationale,
        "reviewer": reviewer,
        "decided_at": decided_at,
        "evidence_refs": list(evidence_refs),
        "decision_gate": {
            "status": "human_decision_recorded",
            "accepted_configuration_id": configuration_id if opens_later_stages else None,
            "allowed_statuses": ["proposed", "accepted", "modified", "rejected", "deferred"],
            "code_assessment_allowed": opens_later_stages,
            "runtime_validation_allowed": opens_later_stages,
        },
        "limitations": [
            "This artifact records a Human decision and does not establish source-code conformity or runtime results.",
            "Runtime validation still requires separate explicit authorization, environment, workload, metrics, and acceptance criteria.",
        ],
    }
    if not opens_later_stages:
        result["limitations"].append(
            "The selected recommendation remains unavailable as a code-assessment or runtime-validation target until an accepted or modified target is recorded."
        )
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recommendation", required=True, help="Path to a Phase 2 recommendation JSON artifact")
    parser.add_argument("--decision", required=True, help="Path to a Human decision JSON object")
    parser.add_argument("--output", default="-", help="Output JSON path, or '-' for stdout")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        recommendation = _load_json(args.recommendation, "recommendation")
        decision = _load_json(args.decision, "decision")
        result = record_decision(recommendation, decision)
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
