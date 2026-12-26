#!/usr/bin/env python3
"""Run a declared, deterministic L3 workload simulation.

The supported model is a discrete-time single-queue service model with a
piecewise-constant arrival rate. It is intentionally a simulation, not a
benchmark or a runtime measurement. Every input must be supplied explicitly.
"""

from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from discover_source_inventory import stable_id


MODEL_ID = "deterministic_single_queue"
MODEL_VERSION = "1.0.0"


def _load_json(path: str) -> dict[str, Any]:
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"unable to read simulation input: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError("simulation input must contain a JSON object")
    return value


def _string(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value


def _decimal(value: Any, field: str, positive: bool = False) -> Decimal:
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"{field} must be numeric") from exc
    if not result.is_finite() or result < 0 or (positive and result == 0):
        raise ValueError(f"{field} must be finite and {'positive' if positive else 'non-negative'}")
    return result


def _number(value: Decimal) -> int | float:
    if value == value.to_integral_value():
        return int(value)
    return float(value)


def _refs(value: Any, field: str) -> list[str]:
    if not isinstance(value, list) or not value or not all(isinstance(item, str) and item.strip() for item in value):
        raise ValueError(f"{field} must be a non-empty array of source references")
    return list(value)


def _param(raw: Any, field: str, unit: str, positive: bool = False) -> tuple[Decimal, dict[str, Any]]:
    if not isinstance(raw, dict):
        raise ValueError(f"{field} must be an object with value, evidence_class, and source_references")
    value = _decimal(raw.get("value"), f"{field}.value", positive=positive)
    if raw.get("unit") != unit:
        raise ValueError(f"{field}.unit must be {unit}")
    evidence_class = _string(raw.get("evidence_class"), f"{field}.evidence_class")
    if evidence_class not in {"observed", "inferred", "assumed", "unknown", "measured"}:
        raise ValueError(f"{field}.evidence_class is not valid for a supplied simulation input")
    source_references = _refs(raw.get("source_references"), f"{field}.source_references")
    return value, {
        "value": _number(value),
        "unit": unit,
        "evidence_class": evidence_class,
        "source_references": source_references,
    }


def simulate(input_model: dict[str, Any]) -> dict[str, Any]:
    simulation_id = _string(input_model.get("simulation_id"), "simulation_id")
    model = input_model.get("model")
    if not isinstance(model, dict):
        raise ValueError("model must be an object")
    model_id = _string(model.get("model_id"), "model.model_id")
    model_version = _string(model.get("version"), "model.version")
    description = _string(model.get("description"), "model.description")
    if model_id != MODEL_ID or model_version != MODEL_VERSION:
        raise ValueError(f"only {MODEL_ID} version {MODEL_VERSION} is supported")
    parameters = input_model.get("parameters")
    if not isinstance(parameters, dict):
        raise ValueError("parameters must be an object")
    duration, duration_output = _param(parameters.get("duration_seconds"), "parameters.duration_seconds", "seconds", positive=True)
    time_step, time_step_output = _param(parameters.get("time_step_seconds"), "parameters.time_step_seconds", "seconds", positive=True)
    service_rate, service_output = _param(parameters.get("service_rate_per_second"), "parameters.service_rate_per_second", "workload_units_per_second", positive=True)
    servers_decimal, servers_output = _param(parameters.get("servers"), "parameters.servers", "servers", positive=True)
    if servers_decimal != servers_decimal.to_integral_value():
        raise ValueError("parameters.servers.value must be an integer")
    initial_queue, initial_queue_output = _param(parameters.get("initial_queue_depth"), "parameters.initial_queue_depth", "workload_units")
    phases = parameters.get("phases")
    if not isinstance(phases, list) or not phases:
        raise ValueError("parameters.phases must be a non-empty array")
    normalized_phases: list[dict[str, Any]] = []
    phase_refs: set[str] = set()
    cursor = Decimal(0)
    for index, phase in enumerate(phases):
        if not isinstance(phase, dict):
            raise ValueError(f"parameters.phases[{index}] must be an object")
        start = _decimal(phase.get("start_seconds"), f"parameters.phases[{index}].start_seconds")
        end = _decimal(phase.get("end_seconds"), f"parameters.phases[{index}].end_seconds")
        if start != cursor or end <= start or end > duration:
            raise ValueError(f"parameters.phases[{index}] must be contiguous and within the duration")
        rate, rate_output = _param(phase.get("arrival_rate_per_second"), f"parameters.phases[{index}].arrival_rate_per_second", "workload_units_per_second")
        phase_refs.update(rate_output["source_references"])
        normalized_phases.append({"start": start, "end": end, "rate": rate, "rate_output": rate_output})
        cursor = end
    if cursor != duration:
        raise ValueError("parameters.phases must cover the complete duration")
    if time_step > duration:
        raise ValueError("parameters.time_step_seconds cannot exceed duration_seconds")
    assumptions = input_model.get("assumptions")
    if not isinstance(assumptions, list) or not assumptions or not all(isinstance(item, str) and item.strip() for item in assumptions):
        raise ValueError("assumptions must be a non-empty array of strings")
    trace: list[dict[str, Any]] = []
    queue = initial_queue
    total_arrivals = Decimal(0)
    total_completed = Decimal(0)
    max_queue = queue
    current = Decimal(0)
    phase_index = 0
    server_capacity = service_rate * servers_decimal
    while current < duration:
        while phase_index < len(normalized_phases) and current >= normalized_phases[phase_index]["end"]:
            phase_index += 1
        if phase_index >= len(normalized_phases):
            raise ValueError("simulation phase coverage ended before duration")
        phase = normalized_phases[phase_index]
        step = min(time_step, duration - current, phase["end"] - current)
        arrivals = phase["rate"] * step
        service_capacity = server_capacity * step
        available = queue + arrivals
        completed = min(available, service_capacity)
        queue = available - completed
        max_queue = max(max_queue, queue)
        total_arrivals += arrivals
        total_completed += completed
        trace.append(
            {
                "start_seconds": _number(current),
                "end_seconds": _number(current + step),
                "arrival_rate_per_second": _number(phase["rate"]),
                "arrivals": _number(arrivals),
                "service_capacity": _number(service_capacity),
                "completed": _number(completed),
                "queue_depth_end": _number(queue),
                "evidence_class": "simulated",
            }
        )
        current += step
    utilization = total_completed / (server_capacity * duration) if server_capacity > 0 and duration > 0 else Decimal(0)
    source_references = sorted(set(duration_output["source_references"] + time_step_output["source_references"] + service_output["source_references"] + servers_output["source_references"] + initial_queue_output["source_references"] + list(phase_refs)))
    normalized_parameters = {
        "duration_seconds": duration_output,
        "time_step_seconds": time_step_output,
        "service_rate_per_second": service_output,
        "servers": servers_output,
        "initial_queue_depth": initial_queue_output,
        "phases": [
            {
                "start_seconds": _number(item["start"]),
                "end_seconds": _number(item["end"]),
                "arrival_rate_per_second": item["rate_output"],
            }
            for item in normalized_phases
        ],
    }
    metrics = {
        "total_arrivals": {"value": _number(total_arrivals), "unit": "workload_units", "evidence_class": "simulated"},
        "total_completed": {"value": _number(total_completed), "unit": "workload_units", "evidence_class": "simulated"},
        "final_queue_depth": {"value": _number(queue), "unit": "workload_units", "evidence_class": "simulated"},
        "maximum_queue_depth": {"value": _number(max_queue), "unit": "workload_units", "evidence_class": "simulated"},
        "throughput": {"value": _number(total_completed / duration), "unit": "workload_units_per_second", "evidence_class": "simulated"},
        "service_utilization_ratio": {"value": _number(utilization), "unit": "ratio", "evidence_class": "simulated"},
        "backlog_present": {"value": queue > 0, "unit": "boolean", "evidence_class": "simulated"},
    }
    limitations = [
        "This output is simulated using a deterministic single-queue model; it is not a runtime measurement or benchmark result.",
        "The model assumes piecewise-constant arrivals, homogeneous service capacity, no failures, no retries, and no downstream limits unless represented by supplied parameters.",
        "The trace is model output and does not establish production capacity, latency, cost, or availability.",
    ]
    input_evidence_classes = [duration_output["evidence_class"], time_step_output["evidence_class"], service_output["evidence_class"], servers_output["evidence_class"], initial_queue_output["evidence_class"]] + [item["rate_output"]["evidence_class"] for item in normalized_phases]
    status = "partial" if "unknown" in input_evidence_classes else "generated"
    return {
        "status": status,
        "simulation_id": simulation_id,
        "maturity_level": "L3",
        "model": {"model_id": model_id, "version": model_version, "description": description},
        "parameters": normalized_parameters,
        "assumptions": list(assumptions),
        "metrics": metrics,
        "trace": trace,
        "source_references": source_references,
        "limitations": limitations,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Declared simulation input JSON")
    parser.add_argument("--output", default="-", help="Output JSON path, or '-' for stdout")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = simulate(_load_json(args.input))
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
