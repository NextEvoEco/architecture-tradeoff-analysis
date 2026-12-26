#!/usr/bin/env python3
"""Build a deterministic, evidence-preserving L2 resource model.

The input is an explicit JSON model of resource observations and workload
scenarios. This helper performs only declared unit conversions and formulas;
it never invents capacity, workload, price, or provider billing values.
Allocation, usage, and billing observations remain separate in the output.
"""

from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from discover_source_inventory import stable_id


EVIDENCE_CLASSES = {"observed", "inferred", "assumed", "calculated", "simulated", "measured", "unknown"}
LAYERS = {"allocation", "usage", "billing"}
DURATION_TO_SECONDS = {
    "seconds": Decimal("1"),
    "minutes": Decimal("60"),
    "hours": Decimal("3600"),
    "days": Decimal("86400"),
}
MEMORY_TO_GIB = {
    "bytes": Decimal(1024) ** 3,
    "KiB": Decimal(1024) ** 2,
    "MiB": Decimal(1024),
    "GiB": Decimal("1"),
    "TiB": Decimal("1024"),
}
RESOURCE_UNITS = {
    "cpu": {"vCPU"},
    "memory": set(MEMORY_TO_GIB),
    "gpu": {"GPU"},
    "storage": set(MEMORY_TO_GIB),
    "network": set(MEMORY_TO_GIB),
    "executions": {"executions"},
}
BILLING_UNITS = {
    "cpu": {"vCPU-hours", "CPU-hours"},
    "memory": {"GiB-hours"},
    "gpu": {"GPU-hours"},
    "storage": {"GiB-months"},
    "network": {"GiB"},
    "executions": {"executions"},
}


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


def _decimal(value: Any, field: str) -> Decimal:
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"{field} must be numeric") from exc
    if not result.is_finite() or result < 0:
        raise ValueError(f"{field} must be a finite non-negative number")
    return result


def _number(value: Decimal) -> int | float:
    if value == value.to_integral_value():
        return int(value)
    return float(value)


def _refs(value: Any, field: str) -> list[str]:
    if not isinstance(value, list) or not value or not all(isinstance(item, str) and item.strip() for item in value):
        raise ValueError(f"{field} must be a non-empty array of source references")
    return list(value)


def _evidence(value: Any, field: str) -> str:
    value = _required_string(value, field)
    if value not in EVIDENCE_CLASSES:
        raise ValueError(f"{field} must be one of: {', '.join(sorted(EVIDENCE_CLASSES))}")
    return value


def _duration(value: Any, unit: Any, field: str) -> tuple[Decimal, str]:
    unit = _required_string(unit, f"{field}.unit")
    if unit not in DURATION_TO_SECONDS:
        raise ValueError(f"{field}.unit is not a supported duration unit: {unit}")
    return _decimal(value, f"{field}.value") * DURATION_TO_SECONDS[unit], "seconds"


def _canonical_resource(resource: str, value: Decimal, unit: str, layer: str, field: str) -> tuple[Decimal, str]:
    if resource not in RESOURCE_UNITS:
        raise ValueError(f"{field}.resource is unsupported: {resource}")
    allowed = BILLING_UNITS[resource] if layer == "billing" else RESOURCE_UNITS[resource]
    if unit not in allowed:
        raise ValueError(f"{field}.unit {unit!r} is incompatible with {resource}/{layer}; allowed: {sorted(allowed)}")
    if layer == "billing":
        return value, unit
    if resource in {"memory", "storage", "network"}:
        return value / MEMORY_TO_GIB[unit], "GiB"
    if resource == "cpu":
        return value, "vCPU"
    if resource == "gpu":
        return value, "GPU"
    return value, unit


def _normalize_observation(raw: dict[str, Any], field: str) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise ValueError(f"{field} must be an object")
    observation_id = _required_string(raw.get("observation_id"), f"{field}.observation_id")
    resource = _required_string(raw.get("resource"), f"{field}.resource")
    layer = _required_string(raw.get("layer"), f"{field}.layer")
    if layer not in LAYERS:
        raise ValueError(f"{field}.layer must be allocation, usage, or billing")
    unit = _required_string(raw.get("unit"), f"{field}.unit")
    value = _decimal(raw.get("value"), f"{field}.value")
    evidence_class = _evidence(raw.get("evidence_class"), f"{field}.evidence_class")
    source_references = _refs(raw.get("source_references"), f"{field}.source_references")
    canonical_value, canonical_unit = _canonical_resource(resource, value, unit, layer, field)
    return {
        "observation_id": observation_id,
        "resource": resource,
        "layer": layer,
        "value": _number(value),
        "unit": unit,
        "canonical_value": _number(canonical_value),
        "canonical_unit": canonical_unit,
        "evidence_class": evidence_class,
        "source_references": source_references,
    }


def _profile(component: dict[str, Any], observations: list[dict[str, Any]]) -> dict[str, Any]:
    component_id = _required_string(component.get("component_id"), "component.component_id")
    resources: dict[str, dict[str, Any]] = {}
    source_references: set[str] = set()
    for observation in observations:
        source_references.update(observation["source_references"])
        resources.setdefault(observation["resource"], {})[observation["layer"]] = observation
    return {
        "profile_id": stable_id("PROFILE", component_id, *(item["observation_id"] for item in observations)),
        "component_id": component_id,
        "resources": resources,
        "source_references": sorted(source_references),
        "limitations": [
            "Allocation, usage, and billing values are preserved as separate layers and are not silently substituted."
        ],
    }


def _calculation(
    scenario_id: str,
    observation: dict[str, Any],
    duration_seconds: Decimal,
    duration_refs: list[str],
) -> dict[str, Any] | None:
    if observation["layer"] == "billing":
        return None
    resource = observation["resource"]
    canonical_value = Decimal(str(observation["canonical_value"]))
    input_refs = sorted(set(observation["source_references"] + duration_refs))
    if resource == "cpu":
        metric, unit = f"cpu_{observation['layer']}_consumption", "CPU-hours"
        value = canonical_value * duration_seconds / Decimal(3600)
        formula = "CPU-hours = vCPU * duration_seconds / 3600"
    elif resource == "memory":
        metric, unit = f"memory_{observation['layer']}_consumption", "GiB-hours"
        value = canonical_value * duration_seconds / Decimal(3600)
        formula = "GiB-hours = memory_GiB * duration_seconds / 3600"
    elif resource == "gpu":
        metric, unit = f"gpu_{observation['layer']}_consumption", "GPU-hours"
        value = canonical_value * duration_seconds / Decimal(3600)
        formula = "GPU-hours = GPU_count * duration_seconds / 3600"
    elif resource == "network":
        metric, unit = f"network_{observation['layer']}_transfer", "GiB"
        value = canonical_value
        formula = "GiB = supplied network quantity converted to GiB"
    elif resource == "executions":
        metric, unit = f"{resource}_{observation['layer']}_count", "executions"
        value = canonical_value
        formula = "executions = supplied execution count"
    else:
        return None
    return {
        "calculation_id": stable_id("CALC", scenario_id, observation["observation_id"], metric),
        "scenario_id": scenario_id,
        "component_id": observation.get("component_id"),
        "metric": metric,
        "value": _number(value),
        "unit": unit,
        "formula": formula,
        "input_references": input_refs,
        "evidence_class": "calculated",
        "limitations": ["This is a deterministic model result, not a runtime measurement or provider billing statement."],
    }


def _utilization_calculations(scenario_id: str, observations: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str], dict[str, dict[str, Any]]] = {}
    for observation in observations:
        if observation["layer"] in {"allocation", "usage"}:
            grouped.setdefault((observation.get("component_id", ""), observation["resource"]), {})[observation["layer"]] = observation
    results: list[dict[str, Any]] = []
    for (component_id, resource), layers in sorted(grouped.items()):
        if "allocation" not in layers or "usage" not in layers:
            continue
        allocation = Decimal(str(layers["allocation"]["canonical_value"]))
        usage = Decimal(str(layers["usage"]["canonical_value"]))
        if allocation == 0:
            continue
        value = usage / allocation
        refs = sorted(set(layers["allocation"]["source_references"] + layers["usage"]["source_references"]))
        results.append(
            {
                "calculation_id": stable_id("CALC", scenario_id, component_id, resource, "utilization"),
                "scenario_id": scenario_id,
                "component_id": component_id,
                "metric": f"{resource}_utilization_ratio",
                "value": _number(value),
                "unit": "ratio",
                "formula": "utilization ratio = usage / comparable allocation",
                "input_references": refs,
                "evidence_class": "calculated",
                "limitations": ["Usage and allocation must represent comparable time and scope; the model does not verify that equivalence."],
            }
        )
    return results


def _cost_terms(scenario: dict[str, Any], duration_seconds: Decimal | None, workload_value: Decimal | None, workload_refs: list[str]) -> tuple[list[dict[str, Any]], dict[str, Any], list[str]]:
    terms = scenario.get("cost_terms", [])
    if not isinstance(terms, list):
        raise ValueError("scenario.cost_terms must be an array")
    output: list[dict[str, Any]] = []
    totals: dict[str, Decimal] = {}
    unresolved: list[str] = []
    for index, raw in enumerate(terms):
        if not isinstance(raw, dict):
            raise ValueError(f"scenario.cost_terms[{index}] must be an object")
        term_id = _required_string(raw.get("term_id"), f"scenario.cost_terms[{index}].term_id")
        category = _required_string(raw.get("category"), f"scenario.cost_terms[{index}].category")
        basis = _required_string(raw.get("basis"), f"scenario.cost_terms[{index}].basis")
        if basis not in {"one_time", "per_scenario", "per_hour", "per_workload_unit"}:
            raise ValueError(f"unsupported cost basis: {basis}")
        currency = _required_string(raw.get("currency"), f"scenario.cost_terms[{index}].currency")
        amount = _decimal(raw.get("amount"), f"scenario.cost_terms[{index}].amount")
        refs = _refs(raw.get("source_references"), f"scenario.cost_terms[{index}].source_references")
        applied: Decimal | None = None
        formula = ""
        if basis in {"one_time", "per_scenario"}:
            applied, formula = amount, "scenario cost = supplied amount"
        elif basis == "per_hour" and duration_seconds is not None:
            applied, formula = amount * duration_seconds / Decimal(3600), "scenario cost = hourly amount * duration_seconds / 3600"
        elif basis == "per_workload_unit" and workload_value is not None:
            applied, formula = amount * workload_value, "scenario cost = unit amount * workload units"
        else:
            unresolved.append(term_id)
        item = {
            "term_id": term_id,
            "category": category,
            "basis": basis,
            "currency": currency,
            "amount": _number(amount),
            "amount_unit": currency,
            "applied_amount": _number(applied) if applied is not None else None,
            "formula": formula or None,
            "source_references": refs,
            "evidence_class": "calculated" if applied is not None else "unknown",
            "limitations": [] if applied is not None else ["Required duration or workload input is unavailable for this cost basis."],
        }
        output.append(item)
        if applied is not None:
            totals[currency] = totals.get(currency, Decimal(0)) + applied
    summary: dict[str, Any] = {
        "totals_by_currency": {currency: _number(totals[currency]) for currency in sorted(totals)},
        "unresolved_terms": unresolved,
    }
    if workload_value is not None and workload_value > 0:
        summary["cost_per_workload_unit"] = {
            currency: _number(total / workload_value) for currency, total in sorted(totals.items())
        }
        summary["cost_per_workload_unit_references"] = sorted(set(workload_refs))
    return output, summary, unresolved


def _sensitivity_ranges(raw_ranges: Any, duration_seconds: Decimal | None) -> tuple[list[dict[str, Any]], list[str]]:
    if raw_ranges is None:
        return [], []
    if not isinstance(raw_ranges, list):
        raise ValueError("scenario.sensitivity_ranges must be an array")
    output: list[dict[str, Any]] = []
    limitations: list[str] = []
    for index, raw in enumerate(raw_ranges):
        if not isinstance(raw, dict):
            raise ValueError(f"scenario.sensitivity_ranges[{index}] must be an object")
        parameter = _required_string(raw.get("parameter"), f"scenario.sensitivity_ranges[{index}].parameter")
        unit = _required_string(raw.get("unit"), f"scenario.sensitivity_ranges[{index}].unit")
        minimum = _decimal(raw.get("minimum"), f"scenario.sensitivity_ranges[{index}].minimum")
        maximum = _decimal(raw.get("maximum"), f"scenario.sensitivity_ranges[{index}].maximum")
        if minimum > maximum:
            raise ValueError(f"sensitivity range minimum exceeds maximum for {parameter}")
        refs = _refs(raw.get("source_references"), f"scenario.sensitivity_ranges[{index}].source_references")
        canonical_min, canonical_max = minimum, maximum
        canonical_unit = unit
        if parameter == "duration":
            canonical_min, canonical_unit = _duration(minimum, unit, f"scenario.sensitivity_ranges[{index}].minimum")
            canonical_max, _ = _duration(maximum, unit, f"scenario.sensitivity_ranges[{index}].maximum")
        output.append(
            {
                "parameter": parameter,
                "minimum": _number(minimum),
                "maximum": _number(maximum),
                "unit": unit,
                "canonical_minimum": _number(canonical_min),
                "canonical_maximum": _number(canonical_max),
                "canonical_unit": canonical_unit,
                "source_references": refs,
            }
        )
        if parameter == "duration" and duration_seconds is None:
            limitations.append("A duration sensitivity range was supplied without a point duration input.")
    return output, limitations


def model(input_model: dict[str, Any]) -> dict[str, Any]:
    model_id = _required_string(input_model.get("model_id"), "model_id")
    components = input_model.get("components")
    scenarios = input_model.get("scenarios")
    if not isinstance(components, list) or not components:
        raise ValueError("components must be a non-empty array")
    if not isinstance(scenarios, list) or not scenarios:
        raise ValueError("scenarios must be a non-empty array")
    observations: dict[str, dict[str, Any]] = {}
    by_component: dict[str, list[dict[str, Any]]] = {}
    profiles: list[dict[str, Any]] = []
    limitations: list[str] = []
    for component_index, component in enumerate(components):
        if not isinstance(component, dict):
            raise ValueError(f"components[{component_index}] must be an object")
        component_id = _required_string(component.get("component_id"), f"components[{component_index}].component_id")
        raw_observations = component.get("resource_observations", [])
        if not isinstance(raw_observations, list):
            raise ValueError(f"components[{component_index}].resource_observations must be an array")
        normalized: list[dict[str, Any]] = []
        for observation_index, raw in enumerate(raw_observations):
            item = _normalize_observation(raw, f"components[{component_index}].resource_observations[{observation_index}]")
            if item["observation_id"] in observations:
                raise ValueError(f"duplicate observation_id: {item['observation_id']}")
            item["component_id"] = component_id
            observations[item["observation_id"]] = item
            normalized.append(item)
        by_component[component_id] = normalized
        profiles.append(_profile(component, normalized))
    output_scenarios: list[dict[str, Any]] = []
    all_calculations: list[dict[str, Any]] = []
    for scenario_index, scenario in enumerate(scenarios):
        if not isinstance(scenario, dict):
            raise ValueError(f"scenarios[{scenario_index}] must be an object")
        scenario_id = _required_string(scenario.get("scenario_id"), f"scenarios[{scenario_index}].scenario_id")
        workload_class = _required_string(scenario.get("workload_class"), f"scenarios[{scenario_index}].workload_class")
        duration_input = scenario.get("duration")
        duration_output: dict[str, Any] | None = None
        duration_seconds: Decimal | None = None
        duration_refs: list[str] = []
        scenario_limitations: list[str] = []
        if duration_input is not None:
            if not isinstance(duration_input, dict):
                raise ValueError(f"scenarios[{scenario_index}].duration must be an object")
            duration_refs = _refs(duration_input.get("source_references"), f"scenarios[{scenario_index}].duration.source_references")
            duration_seconds, canonical_unit = _duration(duration_input.get("value"), duration_input.get("unit"), f"scenarios[{scenario_index}].duration")
            duration_output = {
                "value": duration_input["value"],
                "unit": duration_input["unit"],
                "canonical_value": _number(duration_seconds),
                "canonical_unit": canonical_unit,
                "evidence_class": _evidence(duration_input.get("evidence_class"), f"scenarios[{scenario_index}].duration.evidence_class"),
                "source_references": duration_refs,
            }
        else:
            scenario_limitations.append("Duration is missing; time-based consumption and hourly cost terms remain unknown.")
        workload_input = scenario.get("workload_units")
        workload_output: dict[str, Any] | None = None
        workload_value: Decimal | None = None
        workload_refs: list[str] = []
        if workload_input is not None:
            if not isinstance(workload_input, dict):
                raise ValueError(f"scenarios[{scenario_index}].workload_units must be an object")
            if workload_input.get("unit") != "executions":
                raise ValueError("workload_units.unit must be executions")
            workload_value = _decimal(workload_input.get("value"), f"scenarios[{scenario_index}].workload_units.value")
            workload_refs = _refs(workload_input.get("source_references"), f"scenarios[{scenario_index}].workload_units.source_references")
            workload_output = {
                "value": _number(workload_value),
                "unit": "executions",
                "evidence_class": _evidence(workload_input.get("evidence_class"), f"scenarios[{scenario_index}].workload_units.evidence_class"),
                "source_references": workload_refs,
            }
        else:
            scenario_limitations.append("Workload units are missing; cost per workload unit remains unknown.")
        observation_ids = scenario.get("resource_observation_ids", [])
        if not isinstance(observation_ids, list) or not all(isinstance(item, str) for item in observation_ids):
            raise ValueError(f"scenarios[{scenario_index}].resource_observation_ids must be an array of strings")
        scenario_observations: list[dict[str, Any]] = []
        for observation_id in observation_ids:
            if observation_id not in observations:
                raise ValueError(f"scenario references unknown observation_id: {observation_id}")
            scenario_observations.append(observations[observation_id])
        calculations: list[dict[str, Any]] = []
        if duration_seconds is not None:
            for observation in scenario_observations:
                calculation = _calculation(scenario_id, observation, duration_seconds, duration_refs)
                if calculation is not None:
                    calculations.append(calculation)
        calculations.extend(_utilization_calculations(scenario_id, scenario_observations))
        cost_terms, cost_summary, unresolved_costs = _cost_terms(scenario, duration_seconds, workload_value, workload_refs)
        if unresolved_costs:
            scenario_limitations.append("Some cost terms remain unresolved because required inputs were not supplied.")
        sensitivity_ranges, sensitivity_limitations = _sensitivity_ranges(scenario.get("sensitivity_ranges"), duration_seconds)
        scenario_limitations.extend(sensitivity_limitations)
        source_references = sorted(set(duration_refs + workload_refs + [ref for item in scenario_observations for ref in item["source_references"]] + [ref for term in cost_terms for ref in term["source_references"]]))
        output_scenario = {
            "scenario_id": scenario_id,
            "workload_class": workload_class,
            "duration": duration_output,
            "workload_units": workload_output,
            "calculations": calculations,
            "cost_terms": cost_terms,
            "cost_summary": cost_summary,
            "sensitivity_ranges": sensitivity_ranges,
            "assumptions": list(scenario.get("assumptions", [])) if isinstance(scenario.get("assumptions", []), list) else [],
            "source_references": source_references,
            "limitations": scenario_limitations,
        }
        output_scenarios.append(output_scenario)
        all_calculations.extend(calculations)
        limitations.extend(scenario_limitations)
    return {
        "status": "partial" if limitations else "generated",
        "model_id": model_id,
        "maturity_level": "L2",
        "resource_profiles": profiles,
        "workload_scenarios": output_scenarios,
        "calculations": all_calculations,
        "limitations": sorted(set(limitations)),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Explicit resource-model input JSON")
    parser.add_argument("--output", default="-", help="Output JSON path, or '-' for stdout")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = model(_load_json(args.input, "resource model input"))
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
