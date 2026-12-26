#!/usr/bin/env python3
"""Create a deterministic, read-only L1 assessment of a source repository.

The helper compares a Human-accepted target configuration with architecture
signals found in paths, configuration files, deployment artifacts, dependency
manifests, and source symbols. It intentionally uses bounded markers instead
of pretending to be a complete semantic parser. It never executes source
code, changes the supplied repository, or reports runtime measurements.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

from discover_source_inventory import discover, stable_id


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

SCANNABLE_KINDS = {"source", "dependency_manifest", "configuration", "deployment_configuration", "ci_configuration"}
UNLOCKING_STATUSES = {"accepted", "modified"}

# These are deliberately provider-neutral markers. A marker is evidence for a
# bounded inference, not proof that the corresponding runtime behavior exists.
RULES: dict[str, tuple[tuple[str, tuple[str, ...]], ...]] = {
    "application_architecture": (
        ("service_oriented", (r"(^|/)(services?|workers?)(/|$)", r"\bindependently[ -]deployable\b", r"\bservice boundary\b")),
        ("modular_monolith", (r"(^|/)(modules?|packages?)(/|$)", r"\bmodule boundary\b")),
    ),
    "interaction_model": (
        ("asynchronous_events", (r"(^|/)(events?|messaging|queues?|consumers?|producers?)(/|$)", r"\b(event|queue|topic|broker|publish|subscribe|consumer|producer|amqp|kafka|rabbitmq)\b")),
        ("synchronous_api", (r"(^|/)(api|routes?)(/|$)", r"\b(handle_request|endpoint|route|http|grpc|request|response)\b")),
    ),
    "execution_model": (
        ("on_demand", (r"\b(serverless|faas|lambda|function app|managed task|on[-_ ]demand)\b",)),
        ("scheduled", (r"\b(cron|schedule|scheduler)\b",)),
        ("batch", (r"\b(batch|job)\b",)),
        ("persistent", (r"\b(server\.listen|app\.run|uvicorn|gunicorn|daemon|worker process)\b",)),
    ),
    "deployment_model": (
        ("serverless_functions_or_managed_tasks", (r"\b(serverless|faas|lambda|function app|managed task)\b", r"(^|/)(serverless|functions?)(/|$)")),
        ("containers", (r"(^|/)(dockerfile|docker-compose|compose\.)(/|$)", r"\b(container|kubernetes|k8s|helm)\b")),
    ),
    "infrastructure_management": (
        ("provider_managed_runtime", (r"\b(serverless|faas|managed service|managed runtime|cloud function)\b",)),
        ("self_managed_runtime", (r"\b(kubernetes|k8s|docker-compose|systemd|virtual machine|vm)\b",)),
    ),
    "deployment_topology": (
        ("edge", (r"\b(edge|cdn)\b",)),
        ("distributed", (r"\b(multi[-_ ]region|multi[-_ ]zone|region|zone|distributed)\b",)),
        ("event_driven_components", (r"\b(event|queue|broker|topic)\b",)),
        ("centralized", (r"\b(single[-_ ]application|centralized)\b",)),
    ),
    "state_management": (
        ("externalized_state_and_event_log", (r"\b(database|postgres|mysql|mongodb|redis|dynamodb|s3|object storage|event log|external state|externalized state)\b",)),
        ("stateful", (r"\b(volume|persistent volume|in[-_ ]memory state|global state)\b",)),
    ),
    "scaling_model": (
        ("elastic_on_demand_scaling", (r"\b(serverless|faas|autoscal|auto[-_ ]scale|elastic|concurrency limit|scale[-_ ]out)\b",)),
        ("horizontal_scaling", (r"\b(replicas?|horizontal|scale[-_ ]out)\b",)),
        ("vertical_scaling", (r"\b(vertical|cpu limit|memory limit)\b",)),
        ("fixed_capacity", (r"\b(fixed capacity|replicas?:\s*[1-9])\b",)),
    ),
}

TARGET_ALIASES: dict[str, set[str]] = {
    "modular_services": {"modular_services", "service_oriented", "microservices", "services"},
    "service_oriented": {"service_oriented", "modular_services", "services"},
    "serverless_functions_or_managed_tasks": {"serverless_functions_or_managed_tasks", "faas", "serverless", "managed_tasks"},
    "provider_managed_runtime": {"provider_managed_runtime", "managed_runtime", "serverless", "faas"},
    "event_driven_components": {"event_driven_components", "distributed_event_driven", "asynchronous_events"},
    "externalized_state_and_event_log": {"externalized_state_and_event_log", "externalized_state", "event_log"},
    "elastic_on_demand_scaling": {"elastic_on_demand_scaling", "elastic_scaling", "on_demand_scaling", "serverless"},
    "containers": {"containers", "container", "containerized_application", "containerized_services"},
}


def _load_json(path: str, label: str) -> dict[str, Any]:
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"unable to read {label}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{label} must contain a JSON object")
    return value


def _values(value: Any) -> list[str]:
    if value is None or value == "unknown":
        return []
    if isinstance(value, list):
        return sorted({str(item) for item in value if str(item).strip() and str(item) != "unknown"})
    if isinstance(value, str) and value.strip():
        return [value]
    return []


def _matches(target: str, observed: str) -> bool:
    aliases = TARGET_ALIASES.get(target, {target})
    return observed in aliases or target in TARGET_ALIASES.get(observed, {observed})


def _required_string(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value


def _validate_decision(decision: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    status = decision.get("status")
    gate = decision.get("decision_gate")
    if status not in UNLOCKING_STATUSES or not isinstance(gate, dict) or gate.get("code_assessment_allowed") is not True:
        raise ValueError("code assessment requires an accepted or modified Human decision with code_assessment_allowed=true")
    target = decision.get("target_configuration")
    if not isinstance(target, dict):
        raise ValueError("accepted or modified decisions require target_configuration")
    decision_id = _required_string(decision.get("decision_id"), "decision.decision_id")
    configuration_id = _required_string(target.get("configuration_id"), "target_configuration.configuration_id")
    if decision.get("configuration_id") not in {None, configuration_id}:
        raise ValueError("decision.configuration_id does not match target_configuration.configuration_id")
    return {
        "decision_id": decision_id,
        "status": status,
        "configuration_id": configuration_id,
    }, target


def _source_reference(
    references: dict[str, dict[str, Any]],
    path: str,
    revision: str | None,
    line_start: int | None = None,
    line_end: int | None = None,
) -> str:
    key = (path, line_start, line_end)
    reference_id = stable_id("SRC", path, str(line_start or ""), str(line_end or ""), revision or "")
    references.setdefault(
        reference_id,
        {
            "reference_id": reference_id,
            "path": path,
            "line_start": line_start,
            "line_end": line_end,
            "repository_revision": revision,
            "evidence_class": "observed",
        },
    )
    return reference_id


def _read_scannable_files(root: Path, inventory: dict[str, Any], revision: str | None) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]], list[str]]:
    files: list[dict[str, Any]] = []
    references: dict[str, dict[str, Any]] = {}
    limitations: list[str] = []
    for item in inventory["files"]:
        if item["kind"] not in SCANNABLE_KINDS:
            continue
        path = item["path"]
        _source_reference(references, path, revision)
        try:
            text = (root / Path(path)).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            limitations.append(f"Unable to inspect {path} for architecture markers: {exc}")
            continue
        files.append({"path": path, "kind": item["kind"], "text": text})
    return files, references, limitations


def _classify(
    files: list[dict[str, Any]],
    references: dict[str, dict[str, Any]],
    revision: str | None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    classifications: list[dict[str, Any]] = []
    dimensions: dict[str, Any] = {}
    all_file_refs = sorted(references)
    for dimension in DIMENSIONS:
        matched: dict[str, set[str]] = {}
        compiled = [(value, tuple(re.compile(pattern, re.IGNORECASE) for pattern in patterns)) for value, patterns in RULES[dimension]]
        for item in files:
            path = item["path"]
            path_ref = _source_reference(references, path, revision)
            for value, patterns in compiled:
                for pattern in patterns:
                    path_match = pattern.search(path)
                    if path_match:
                        matched.setdefault(value, set()).add(path_ref)
                    for line_number, line in enumerate(item["text"].splitlines(), start=1):
                        if pattern.search(line):
                            matched.setdefault(value, set()).add(_source_reference(references, path, revision, line_number, line_number))
                            break
        values = sorted(matched)
        source_references = sorted({ref for refs in matched.values() for ref in refs})
        if values:
            value: str | list[str] = values[0] if len(values) == 1 else values
            evidence_class = "inferred"
            confidence = "The value is derived from one or more deterministic path/content markers recorded as observed source references."
            limitations = ["The marker heuristic does not prove complete component boundaries or runtime behavior."]
        else:
            value = "unknown"
            evidence_class = "unknown"
            source_references = all_file_refs[:1]
            confidence = "No supported marker was detected in the scanned source/configuration scope."
            limitations = ["No supported static marker was detected; the dimension remains unknown rather than being inferred from absence alone."]
        classification_id = stable_id("CLASS", dimension, json.dumps(value, sort_keys=True), *(source_references or ["none"]))
        classifications.append(
            {
                "classification_id": classification_id,
                "dimension": dimension,
                "value": value,
                "evidence_class": evidence_class,
                "source_references": source_references,
                "analysis_method": "Deterministic path-and-marker heuristic over source, configuration, deployment, CI, and dependency-manifest files.",
                "confidence_justification": confidence,
                "limitations": limitations,
            }
        )
        dimensions[dimension] = value
    return classifications, dimensions


def _components(inventory: dict[str, Any], references: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    relevant = [item for item in inventory["files"] if item["kind"] in SCANNABLE_KINDS]
    groups: dict[tuple[str, str], list[dict[str, Any]]] = {}
    groups[("repository", "repository")] = relevant
    for item in relevant:
        if item["kind"] == "source":
            path = Path(item["path"])
            name = path.parts[0] if len(path.parts) > 1 else "."
            groups.setdefault(("source_boundary", name), []).append(item)
        elif item["kind"] in {"deployment_configuration", "ci_configuration"}:
            groups.setdefault(("deployment_boundary", "deployment"), []).append(item)
        else:
            groups.setdefault(("configuration_boundary", "configuration"), []).append(item)
    result: list[dict[str, Any]] = []
    for (kind, name), items in sorted(groups.items()):
        paths = sorted(item["path"] for item in items)
        refs = sorted({_source_reference(references, path, None) for path in paths})
        result.append(
            {
                "component_id": stable_id("COMP", kind, name, *paths),
                "name": name,
                "kind": kind,
                "paths": paths,
                "source_references": refs,
                "evidence_class": "observed",
            }
        )
    return result


def _compare(
    target: dict[str, Any],
    classifications: list[dict[str, Any]],
    source_references: dict[str, dict[str, Any]],
    components: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    classification_by_dimension = {item["dimension"]: item for item in classifications}
    component_id = next(item["component_id"] for item in components if item["kind"] == "repository")
    findings: list[dict[str, Any]] = []
    for dimension in DIMENSIONS:
        target_value = target.get("dimensions", {}).get(dimension)
        target_values = _values(target_value)
        current = classification_by_dimension[dimension]
        observed_value = current["value"]
        observed_values = _values(observed_value)
        if not target_values:
            status = "unknown"
            evidence_class = "unknown"
            result = "The accepted target does not specify this architecture dimension."
            confidence = "No target value is available for comparison."
        elif not observed_values:
            status = "unknown" if current["evidence_class"] == "unknown" and not current["source_references"] else "missing"
            evidence_class = "unknown"
            result = "No supported implementation marker was detected for the target dimension in the supplied source scope."
            confidence = "The source scope was inspected, but static absence of a marker does not prove runtime absence."
        else:
            matched_count = sum(any(_matches(wanted, observed) for observed in observed_values) for wanted in target_values)
            if matched_count == len(target_values):
                status = "implemented"
                result = f"Observed source markers support all target values: {', '.join(target_values)}."
            elif matched_count > 0:
                status = "partially_implemented"
                result = f"Observed source markers support {matched_count} of {len(target_values)} target values."
            else:
                status = "conflicting"
                result = f"Observed value(s) {', '.join(observed_values)} do not match target value(s) {', '.join(target_values)}."
            evidence_class = "inferred"
            confidence = "The status is a deterministic comparison of target values with marker-derived static classifications."
        refs = current["source_references"] or sorted(source_references)[:1]
        limitations = [
            "Static source evidence cannot establish runtime behavior, capacity, latency, cost, or failure frequency.",
            "Marker coverage is bounded and language/provider neutral; unsupported patterns remain unknown.",
        ]
        validation = [f"Validate the {dimension} target with an architecture review and, where behavior matters, an authorized runtime check."]
        migration = []
        if status in {"missing", "conflicting", "partially_implemented"}:
            migration.append(f"Review the source boundary for {dimension} before treating the target as an implementation plan.")
        finding = {
            "finding_id": stable_id("FIND", target["configuration_id"], dimension, status, json.dumps(target_value, sort_keys=True)),
            "component_id": component_id,
            "architecture_configuration": target["configuration_id"],
            "dimension": dimension,
            "status": status,
            "target_value": target_value if target_value is not None else None,
            "observed_value": observed_value if observed_value is not None else None,
            "evidence_class": evidence_class,
            "source_references": refs,
            "target_evidence_refs": list(target.get("evidence_refs", [])),
            "analysis_method": "Deterministic comparison of the accepted target configuration with marker-derived L1 classifications.",
            "assumptions": ["The supplied repository scope is the intended static assessment boundary."],
            "result": result,
            "confidence_justification": confidence,
            "limitations": limitations,
            "required_validation": validation,
            "migration_implications": migration,
        }
        findings.append(finding)
    return findings


def assess(
    repository: str,
    decision: dict[str, Any],
    revision: str | None = None,
    include_paths: list[str] | None = None,
    exclude_paths: list[str] | None = None,
) -> dict[str, Any]:
    decision_meta, target = _validate_decision(decision)
    root = Path(repository).expanduser().resolve()
    inventory = discover(repository, revision=revision, include_paths=include_paths, exclude_paths=exclude_paths)
    files, references, limitations = _read_scannable_files(root, inventory, revision)
    classifications, dimensions = _classify(files, references, revision)
    components = _components(inventory, references)
    findings = _compare(target, classifications, references, components)
    current_refs = sorted({ref for item in classifications for ref in item["source_references"]})
    current_configuration = {
        "configuration_id": stable_id("CURRENT", inventory["inventory_id"], revision or "unknown"),
        "name": "Current source configuration",
        "dimensions": dimensions,
        "evidence_refs": current_refs,
        "status": "inferred" if current_refs else "unknown",
        "limitations": [
            "This configuration is a static source classification, not a statement about the running environment.",
            "Values are limited to deterministic marker coverage and may remain unknown.",
        ],
    }
    limitations.extend([
        "The assessment is read-only and does not execute source code or contact external services.",
        "The assessment compares static evidence with the accepted Human target; it does not decide whether the target should be changed.",
        "No runtime measurement, capacity, utilization, billing, or benchmark result is produced.",
    ])
    if not revision:
        limitations.append("Repository revision was not supplied and remains unknown.")
    if inventory["status"] == "partial":
        limitations.append("Source inventory was partial; affected classifications remain subject to review.")
    assessment_id = stable_id("ASSESS", decision_meta["decision_id"], inventory["inventory_id"], target["configuration_id"])
    return {
        "status": "generated",
        "assessment_id": assessment_id,
        "maturity_level": "L1",
        "repository": inventory["repository"],
        "target_decision": decision_meta,
        "target_configuration": copy.deepcopy(target),
        "current_configuration": current_configuration,
        "components": components,
        "classifications": classifications,
        "findings": findings,
        "source_references": sorted(references.values(), key=lambda item: (item["path"], item["line_start"] or 0, item["reference_id"])),
        "limitations": limitations,
        "required_validation": [
            "Have a Human reviewer confirm component boundaries and marker interpretations.",
            "Use an explicitly authorized runtime validation plan for claims about performance, scale, resource usage, cost, or failure behavior.",
        ],
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", required=True, help="Repository directory to inspect")
    parser.add_argument("--decision", required=True, help="Accepted or modified Human decision JSON artifact")
    parser.add_argument("--revision", help="Supplied repository revision; omitted means unknown")
    parser.add_argument("--include", nargs="*", default=[], help="Relative paths to include")
    parser.add_argument("--exclude", nargs="*", default=[], help="Relative paths to exclude")
    parser.add_argument("--output", default="-", help="Output JSON path, or '-' for stdout")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        decision = _load_json(args.decision, "decision")
        result = assess(args.repository, decision, args.revision, args.include, args.exclude)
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
