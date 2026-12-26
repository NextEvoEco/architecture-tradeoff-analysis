#!/usr/bin/env python3
"""Build a deterministic L4 runtime-validation plan without executing checks.

The helper requires an accepted or modified Human decision, an explicit
environment, comparable workload controls, metrics, and acceptance criteria.
It creates planned checks only. It never starts a target, collects a metric,
changes an environment, or claims that a benchmark passed.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


EVIDENCE_CLASSES = {"observed", "inferred", "assumed", "unknown"}
UNLOCKING_STATUSES = {"accepted", "modified"}
REQUIRED_CONTROL_IDS = {"functionality", "workload", "service_quality"}
OPERATORS = {"<", "<=", "=", ">=", ">"}


def _load_json(path: str) -> dict[str, Any]:
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"unable to read validation input: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError("validation input must contain a JSON object")
    return value


def _string(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value


def _strings(value: Any, field: str, required: bool = True) -> list[str]:
    if not isinstance(value, list) or (required and not value) or not all(isinstance(item, str) and item.strip() for item in value):
        suffix = "non-empty " if required else ""
        raise ValueError(f"{field} must be a {suffix}array of non-empty strings")
    return list(value)


def _decision_gate(decision: Any) -> dict[str, Any]:
    if not isinstance(decision, dict):
        raise ValueError("decision must be an architecture-decision object")
    decision_id = decision.get("decision_id")
    if decision_id is not None:
        decision_id = _string(decision_id, "decision.decision_id")
    status = decision.get("status", "unknown")
    if not isinstance(status, str):
        raise ValueError("decision.status must be a string")
    gate = decision.get("decision_gate")
    if not isinstance(gate, dict):
        raise ValueError("decision.decision_gate must be an object")
    allowed = gate.get("runtime_validation_allowed", False)
    if not isinstance(allowed, bool):
        raise ValueError("decision.decision_gate.runtime_validation_allowed must be boolean")
    target_id = decision.get("configuration_id")
    if target_id is None:
        target_id = gate.get("accepted_configuration_id")
    if target_id is not None:
        target_id = _string(target_id, "decision.configuration_id")
    return {
        "decision_id": decision_id,
        "decision_status": status,
        "runtime_validation_allowed": allowed,
        "target_configuration_id": target_id,
    }


def _blocked_result(plan_id: str, gate: dict[str, Any], source_references: list[str]) -> dict[str, Any]:
    return {
        "status": "blocked_by_decision",
        "plan_id": plan_id,
        "maturity_level": "L4",
        "decision_gate": gate,
        "execution_boundary": {
            "execution_authorized": False,
            "execution_status": "not_applicable",
            "authorization_references": [],
            "modification_allowed": False,
            "evidence_class": "unknown",
        },
        "environment": None,
        "scenarios": [],
        "metrics": [],
        "acceptance_criteria": [],
        "checks": [],
        "source_references": source_references,
        "limitations": [
            "Runtime validation planning is blocked until a Human records an accepted or modified target with runtime_validation_allowed=true.",
            "No environment was inspected and no validation check was executed.",
        ],
    }


def _environment(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise ValueError("environment must be an object")
    return {
        "environment_id": _string(raw.get("environment_id"), "environment.environment_id"),
        "description": _string(raw.get("description"), "environment.description"),
        "revision": _string(raw.get("revision"), "environment.revision"),
        "isolation": _string(raw.get("isolation"), "environment.isolation"),
        "data_policy": _string(raw.get("data_policy"), "environment.data_policy"),
        "source_references": _strings(raw.get("source_references"), "environment.source_references"),
    }


def _workload(raw: Any, field: str) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise ValueError(f"{field} must be an object")
    evidence_class = _string(raw.get("evidence_class"), f"{field}.evidence_class")
    if evidence_class not in EVIDENCE_CLASSES:
        raise ValueError(f"{field}.evidence_class must be one of: {', '.join(sorted(EVIDENCE_CLASSES))}")
    parameters = raw.get("parameters")
    if not isinstance(parameters, dict):
        raise ValueError(f"{field}.parameters must be an object")
    return {
        "profile_id": _string(raw.get("profile_id"), f"{field}.profile_id"),
        "description": _string(raw.get("description"), f"{field}.description"),
        "parameters": parameters,
        "evidence_class": evidence_class,
        "source_references": _strings(raw.get("source_references"), f"{field}.source_references"),
    }


def _scenarios(raw: Any, metric_ids: set[str], criterion_ids: set[str]) -> list[dict[str, Any]]:
    if not isinstance(raw, list) or not raw:
        raise ValueError("scenarios must be a non-empty array")
    result: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, item in enumerate(raw):
        field = f"scenarios[{index}]"
        if not isinstance(item, dict):
            raise ValueError(f"{field} must be an object")
        scenario_id = _string(item.get("scenario_id"), f"{field}.scenario_id")
        if scenario_id in seen:
            raise ValueError(f"duplicate scenario_id: {scenario_id}")
        seen.add(scenario_id)
        controls = item.get("comparability_controls")
        if not isinstance(controls, list) or not controls:
            raise ValueError(f"{field}.comparability_controls must be a non-empty array")
        normalized_controls: list[dict[str, Any]] = []
        control_ids: set[str] = set()
        for control_index, control in enumerate(controls):
            control_field = f"{field}.comparability_controls[{control_index}]"
            if not isinstance(control, dict):
                raise ValueError(f"{control_field} must be an object")
            control_id = _string(control.get("control_id"), f"{control_field}.control_id")
            if control_id not in REQUIRED_CONTROL_IDS:
                raise ValueError(f"{control_field}.control_id must identify functionality, workload, or service_quality")
            control_ids.add(control_id)
            normalized_controls.append(
                {
                    "control_id": control_id,
                    "description": _string(control.get("description"), f"{control_field}.description"),
                    "source_references": _strings(control.get("source_references"), f"{control_field}.source_references"),
                }
            )
        missing_controls = REQUIRED_CONTROL_IDS - control_ids
        if missing_controls:
            raise ValueError(f"{field}.comparability_controls is missing: {', '.join(sorted(missing_controls))}")
        scenario_metric_ids = _strings(item.get("metric_ids"), f"{field}.metric_ids")
        unknown_metrics = set(scenario_metric_ids) - metric_ids
        if unknown_metrics:
            raise ValueError(f"{field}.metric_ids contains unknown metrics: {', '.join(sorted(unknown_metrics))}")
        scenario_criterion_ids = _strings(item.get("acceptance_criteria_ids"), f"{field}.acceptance_criteria_ids")
        unknown_criteria = set(scenario_criterion_ids) - criterion_ids
        if unknown_criteria:
            raise ValueError(f"{field}.acceptance_criteria_ids contains unknown criteria: {', '.join(sorted(unknown_criteria))}")
        result.append(
            {
                "scenario_id": scenario_id,
                "purpose": _string(item.get("purpose"), f"{field}.purpose"),
                "workload": _workload(item.get("workload"), f"{field}.workload"),
                "comparability_controls": normalized_controls,
                "metric_ids": scenario_metric_ids,
                "acceptance_criteria_ids": scenario_criterion_ids,
                "reproducible_instructions": _strings(item.get("reproducible_instructions"), f"{field}.reproducible_instructions"),
                "source_references": _strings(item.get("source_references"), f"{field}.source_references"),
            }
        )
    return result


def _metrics(raw: Any) -> list[dict[str, Any]]:
    if not isinstance(raw, list) or not raw:
        raise ValueError("metrics must be a non-empty array")
    result: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, item in enumerate(raw):
        field = f"metrics[{index}]"
        if not isinstance(item, dict):
            raise ValueError(f"{field} must be an object")
        metric_id = _string(item.get("metric_id"), f"{field}.metric_id")
        if metric_id in seen:
            raise ValueError(f"duplicate metric_id: {metric_id}")
        seen.add(metric_id)
        result.append(
            {
                "metric_id": metric_id,
                "name": _string(item.get("name"), f"{field}.name"),
                "unit": _string(item.get("unit"), f"{field}.unit"),
                "collection_method": _string(item.get("collection_method"), f"{field}.collection_method"),
                "status": "planned",
                "evidence_class": "unknown",
                "source_references": _strings(item.get("source_references"), f"{field}.source_references"),
            }
        )
    return result


def _criteria(raw: Any, metric_ids: set[str]) -> list[dict[str, Any]]:
    if not isinstance(raw, list) or not raw:
        raise ValueError("acceptance_criteria must be a non-empty array")
    result: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, item in enumerate(raw):
        field = f"acceptance_criteria[{index}]"
        if not isinstance(item, dict):
            raise ValueError(f"{field} must be an object")
        criterion_id = _string(item.get("criterion_id"), f"{field}.criterion_id")
        if criterion_id in seen:
            raise ValueError(f"duplicate criterion_id: {criterion_id}")
        seen.add(criterion_id)
        metric_id = _string(item.get("metric_id"), f"{field}.metric_id")
        if metric_id not in metric_ids:
            raise ValueError(f"{field}.metric_id is not declared in metrics: {metric_id}")
        operator = _string(item.get("operator"), f"{field}.operator")
        if operator not in OPERATORS:
            raise ValueError(f"{field}.operator is not supported")
        threshold = item.get("threshold")
        if not isinstance(threshold, dict):
            raise ValueError(f"{field}.threshold must be an object")
        if "value" not in threshold or isinstance(threshold["value"], bool):
            raise ValueError(f"{field}.threshold.value must be supplied")
        result.append(
            {
                "criterion_id": criterion_id,
                "metric_id": metric_id,
                "operator": operator,
                "threshold": {
                    "value": threshold["value"],
                    "unit": _string(threshold.get("unit"), f"{field}.threshold.unit"),
                },
                "evidence_class": _string(item.get("evidence_class"), f"{field}.evidence_class"),
                "source_references": _strings(item.get("source_references"), f"{field}.source_references"),
            }
        )
        if result[-1]["evidence_class"] not in EVIDENCE_CLASSES:
            raise ValueError(f"{field}.evidence_class is not supported")
    return result


def _authorization(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise ValueError("authorization must be an object")
    authorized = raw.get("execution_authorized", False)
    if not isinstance(authorized, bool):
        raise ValueError("authorization.execution_authorized must be boolean")
    references = _strings(raw.get("authorization_references", []), "authorization.authorization_references", required=False)
    if authorized and not references:
        raise ValueError("authorized execution requires authorization.authorization_references")
    return {
        "execution_authorized": authorized,
        "authorization_references": references,
        "execution_status": "authorized_not_executed" if authorized else "not_authorized",
    }


def plan(input_model: dict[str, Any]) -> dict[str, Any]:
    plan_id = _string(input_model.get("plan_id"), "plan_id")
    source_references = _strings(input_model.get("source_references"), "source_references")
    gate = _decision_gate(input_model.get("decision"))
    if gate["decision_status"] not in UNLOCKING_STATUSES or not gate["runtime_validation_allowed"]:
        return _blocked_result(plan_id, gate, source_references)

    environment = _environment(input_model.get("environment"))
    metrics = _metrics(input_model.get("metrics"))
    metric_ids = {item["metric_id"] for item in metrics}
    criteria = _criteria(input_model.get("acceptance_criteria"), metric_ids)
    criterion_ids = {item["criterion_id"] for item in criteria}
    scenarios = _scenarios(input_model.get("scenarios"), metric_ids, criterion_ids)
    authorization = _authorization(input_model.get("authorization", {}))
    checks = [
        {
            "check_id": f"{plan_id}-{scenario['scenario_id']}",
            "scenario_id": scenario["scenario_id"],
            "metric_ids": scenario["metric_ids"],
            "acceptance_criteria_ids": scenario["acceptance_criteria_ids"],
            "reproducible_instructions": scenario["reproducible_instructions"],
            "status": "planned",
            "evidence_class": "unknown",
            "source_references": sorted(set(scenario["source_references"] + environment["source_references"])),
        }
        for scenario in scenarios
    ]
    limitations = [
        "This artifact is a runtime-validation plan; no target system was started and no check was executed.",
        "Metrics remain unknown until an authorized execution captures actual results.",
        "The plan does not establish capacity, latency, cost, availability, or benchmark success.",
        "Execution must preserve the declared environment revision, comparable workload controls, and acceptance criteria.",
    ]
    return {
        "status": "planned",
        "plan_id": plan_id,
        "maturity_level": "L4",
        "decision_gate": gate,
        "execution_boundary": {
            "execution_authorized": authorization["execution_authorized"],
            "execution_status": authorization["execution_status"],
            "authorization_references": authorization["authorization_references"],
            "modification_allowed": False,
            "evidence_class": "unknown",
        },
        "environment": environment,
        "scenarios": scenarios,
        "metrics": metrics,
        "acceptance_criteria": criteria,
        "checks": checks,
        "source_references": source_references,
        "limitations": limitations,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Path to a validation-plan input JSON object")
    parser.add_argument("--output", default="-", help="Output JSON path, or '-' for stdout")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = plan(_load_json(args.input))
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
