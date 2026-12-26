#!/usr/bin/env python3
"""Compare architecture configurations without ranking or accepting one.

The helper consumes the bounded recommendation artifact and a selected
baseline configuration. It produces dimension-level trade-offs, preserves
applicability/exclusions and operational or migration implications, and keeps
the Human decision as a separate required state.
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
from typing import Any

from discover_source_inventory import stable_id


DIMENSIONS = (
    "application_architecture",
    "interaction_model",
    "execution_model",
    "deployment_model",
    "infrastructure_management",
    "deployment_topology",
    "state_management",
    "scaling_model",
)


def _load_json(path: str, label: str) -> dict[str, Any]:
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"unable to read {label}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{label} must contain a JSON object")
    return value


def _required_string(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value


def _values(value: Any) -> list[str]:
    if value is None or value == "unknown":
        return []
    if isinstance(value, list):
        return sorted({str(item) for item in value if str(item).strip() and str(item) != "unknown"})
    if isinstance(value, str) and value.strip():
        return [value]
    return []


def _list(value: Any) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ValueError("configuration narrative fields must be arrays of strings")
    return list(value)


def _decision_state(decision: dict[str, Any] | None) -> dict[str, Any]:
    if decision is None:
        return {"status": "not_recorded", "required": True, "accepted_configuration_id": None}
    status = decision.get("status")
    if status not in {"proposed", "accepted", "modified", "rejected", "deferred"}:
        raise ValueError("decision.status is invalid")
    accepted_id = decision.get("configuration_id") if status in {"accepted", "modified"} else None
    result = {
        "status": status,
        "required": True,
        "accepted_configuration_id": accepted_id,
    }
    if isinstance(decision.get("decision_id"), str):
        result["decision_id"] = decision["decision_id"]
    return result


def compare(
    recommendation: dict[str, Any],
    baseline_configuration_id: str,
    decision: dict[str, Any] | None = None,
) -> dict[str, Any]:
    recommendation_id = _required_string(recommendation.get("recommendation_id"), "recommendation.recommendation_id")
    options = recommendation.get("options")
    if not isinstance(options, list) or not options:
        raise ValueError("recommendation.options must be a non-empty array")
    by_id: dict[str, dict[str, Any]] = {}
    for option in options:
        if not isinstance(option, dict):
            raise ValueError("every recommendation option must be an object")
        option_id = _required_string(option.get("configuration_id"), "option.configuration_id")
        if option_id in by_id:
            raise ValueError(f"duplicate configuration_id: {option_id}")
        by_id[option_id] = option
    if baseline_configuration_id not in by_id:
        raise ValueError(f"baseline configuration is not present in recommendation: {baseline_configuration_id}")
    baseline = by_id[baseline_configuration_id]
    if baseline.get("applicability") == "excluded":
        raise ValueError("an excluded configuration cannot be used as the baseline")
    alternatives: list[dict[str, Any]] = []
    exclusions: list[dict[str, Any]] = []
    tradeoffs: list[dict[str, Any]] = []
    limitations: list[str] = [
        "This report exposes conditions and dimension-level differences; it does not rank configurations or compute a universal score.",
        "Recommendation configurations are hypotheses or conditional options and do not establish implementation or runtime results.",
    ]
    baseline_dimensions = baseline.get("dimensions", {}) if isinstance(baseline.get("dimensions", {}), dict) else {}
    for option_id in sorted(by_id):
        option = by_id[option_id]
        if option_id == baseline_configuration_id:
            continue
        refs = sorted(set(_list(baseline.get("evidence_refs")) + _list(option.get("evidence_refs"))))
        if option.get("applicability") == "excluded":
            exclusions.append(
                {
                    "configuration_id": option_id,
                    "name": option.get("name", option_id),
                    "reason": option.get("exclusion_reason") or "The recommendation marked this configuration as excluded.",
                    "source_references": refs,
                }
            )
            continue
        alternatives.append(copy.deepcopy(option))
        option_dimensions = option.get("dimensions", {}) if isinstance(option.get("dimensions", {}), dict) else {}
        for dimension in DIMENSIONS:
            baseline_value = baseline_dimensions.get(dimension)
            alternative_value = option_dimensions.get(dimension)
            base_values = _values(baseline_value)
            alternative_values = _values(alternative_value)
            if not base_values or not alternative_values:
                change = "unknown"
                evidence_class = "unknown"
                limitations_for_tradeoff = ["One or both configurations do not specify a comparable value for this dimension."]
            elif base_values == alternative_values:
                change = "unchanged"
                evidence_class = "inferred"
                limitations_for_tradeoff = []
            else:
                change = "changed"
                evidence_class = "inferred"
                limitations_for_tradeoff = ["The difference describes configuration choices, not measured superiority."]
            tradeoffs.append(
                {
                    "tradeoff_id": stable_id("TRADE", recommendation_id, baseline_configuration_id, option_id, dimension),
                    "alternative_configuration_id": option_id,
                    "dimension": dimension,
                    "baseline_value": baseline_value if baseline_value is not None else None,
                    "alternative_value": alternative_value if alternative_value is not None else None,
                    "change": change,
                    "evidence_class": evidence_class,
                    "conditions": _list(option.get("decision_conditions")),
                    "benefits": _list(option.get("benefits")),
                    "costs": _list(option.get("costs")),
                    "risks": _list(option.get("risks")),
                    "migration_implications": _list(option.get("migration_implications")),
                    "operational_implications": _list(option.get("operational_implications")),
                    "validation_needs": _list(option.get("validation_needs")),
                    "source_references": refs,
                    "limitations": limitations_for_tradeoff,
                }
            )
    if not alternatives and not exclusions:
        limitations.append("No alternative configuration remained applicable after the baseline was selected.")
    human_decision = _decision_state(decision)
    return {
        "status": "partial" if any(item["change"] == "unknown" for item in tradeoffs) else "generated",
        "report_id": stable_id("REPORT", recommendation_id, baseline_configuration_id),
        "baseline_configuration": copy.deepcopy(baseline),
        "alternative_configurations": alternatives,
        "tradeoffs": tradeoffs,
        "exclusions": exclusions,
        "human_decision": human_decision,
        "limitations": limitations,
    }


def build_parser() -> Any:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recommendation", required=True, help="Recommendation JSON artifact")
    parser.add_argument("--baseline-id", required=True, help="Configuration ID used as comparison baseline")
    parser.add_argument("--decision", help="Optional separate Human decision JSON artifact to preserve")
    parser.add_argument("--output", default="-", help="Output JSON path, or '-' for stdout")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        recommendation = _load_json(args.recommendation, "recommendation")
        decision = _load_json(args.decision, "decision") if args.decision else None
        result = compare(recommendation, args.baseline_id, decision)
    except (OSError, ValueError) as exc:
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
