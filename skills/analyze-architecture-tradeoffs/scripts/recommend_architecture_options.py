#!/usr/bin/env python3
"""Generate deterministic architecture options from normalized drivers.

This helper is a Phase 2 recommendation scaffold. It exposes independent
architecture dimensions and conditions without ranking options or accepting a
Human architecture decision. It deliberately uses only explicit answer status
and a small set of stable markers; semantic interpretation remains an AI or
Human responsibility.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


KNOWN_CANDIDATES: dict[str, dict[str, Any]] = {
    "modular_monolith": {
        "name": "Modular monolith with a separately scalable deployment unit",
        "dimensions": {
            "application_architecture": "modular_monolith",
            "interaction_model": ["synchronous_api", "asynchronous_internal_boundary"],
            "execution_model": "long_running_process",
            "deployment_model": "containerized_application",
            "infrastructure_management": "managed_or_self_managed_runtime",
            "deployment_topology": "single_application_unit",
            "state_management": "externalized_or_managed_state",
            "scaling_model": "horizontal_application_scaling",
        },
        "benefits": [
            "Keeps module boundaries in one deployable application and limits distributed-system overhead.",
            "Allows a single operational boundary while the team validates domain boundaries.",
        ],
        "costs": [
            "Independent deployment and scaling of internal modules require additional extraction or deployment work.",
            "A shared process can couple failure domains and release timing.",
        ],
        "risks": [
            "Module boundaries may erode if dependency rules are not enforced.",
            "A single deployment unit may become a scaling bottleneck for uneven workloads.",
        ],
        "operational_implications": [
            "Operate one primary application unit, with explicit module ownership and observability boundaries.",
        ],
        "migration_implications": [
            "Prefer incremental module isolation before introducing network or event boundaries.",
        ],
        "assumptions": [
            "The workload can initially share one process and one deployment lifecycle.",
        ],
        "validation_needs": [
            "Measure peak and burst behavior for the shared deployment unit.",
            "Verify failure isolation and deployment impact between modules.",
        ],
        "decision_conditions": [
            "Prefer when operational simplicity and a single release boundary outweigh independent scaling needs.",
        ],
    },
    "containerized_services": {
        "name": "Containerized service units with explicit service boundaries",
        "dimensions": {
            "application_architecture": "service_oriented",
            "interaction_model": ["synchronous_api", "asynchronous_messaging"],
            "execution_model": "long_running_processes",
            "deployment_model": "containers",
            "infrastructure_management": "managed_container_platform",
            "deployment_topology": "multiple_service_units",
            "state_management": "externalized_state_per_boundary",
            "scaling_model": "horizontal_service_scaling",
        },
        "benefits": [
            "Supports independent deployment and scaling of service units.",
            "Makes service-level resource and failure boundaries explicit.",
        ],
        "costs": [
            "Adds service networking, deployment, observability, and ownership overhead.",
            "Requires explicit contract, retry, timeout, and idempotency rules.",
        ],
        "risks": [
            "Distributed calls can increase tail latency and failure modes.",
            "Service boundaries may be premature when domain ownership is not stable.",
        ],
        "operational_implications": [
            "Operate multiple deployable units with shared platform, tracing, and incident practices.",
        ],
        "migration_implications": [
            "Extract only boundaries supported by ownership, contracts, and an observable workload path.",
        ],
        "assumptions": [
            "The team can operate multiple service units and their contracts.",
        ],
        "validation_needs": [
            "Measure service-to-service latency, retry behavior, and dependency failure isolation.",
            "Verify scale-out time and capacity per service unit.",
        ],
        "decision_conditions": [
            "Prefer when independent deployment, ownership, or scaling is a confirmed driver and the team can absorb distributed-system operations.",
        ],
    },
    "event_driven_serverless": {
        "name": "Event-driven on-demand execution with managed service boundaries",
        "dimensions": {
            "application_architecture": "modular_services",
            "interaction_model": ["synchronous_api", "asynchronous_events"],
            "execution_model": "on_demand",
            "deployment_model": "serverless_functions_or_managed_tasks",
            "infrastructure_management": "provider_managed_runtime",
            "deployment_topology": "event_driven_components",
            "state_management": "externalized_state_and_event_log",
            "scaling_model": "elastic_on_demand_scaling",
        },
        "benefits": [
            "Aligns on-demand execution with bursty or elastic workload drivers.",
            "Reduces direct management of idle execution capacity when the platform limits are acceptable.",
        ],
        "costs": [
            "Adds event, platform, observability, and provider-specific operational constraints.",
            "Long-running or high-throughput paths may require separate execution models.",
        ],
        "risks": [
            "Cold starts, concurrency limits, event duplication, and downstream throttling may affect behavior.",
            "Provider or platform coupling can increase migration effort.",
        ],
        "operational_implications": [
            "Operate event contracts, dead-letter handling, idempotency, tracing, and platform quotas.",
        ],
        "migration_implications": [
            "Separate event-safe and idempotent paths before moving work to on-demand execution.",
        ],
        "assumptions": [
            "The workload can be decomposed into bounded invocations or managed tasks.",
        ],
        "validation_needs": [
            "Measure cold-start latency, burst scale-out time, concurrency limits, and recovery behavior.",
            "Verify event delivery, duplicate handling, and downstream dependency limits.",
        ],
        "decision_conditions": [
            "Prefer when elastic or burst handling is important and the workload fits bounded, observable, and idempotent execution paths.",
        ],
    },
    "hybrid": {
        "name": "Hybrid architecture with workload-specific execution models",
        "dimensions": {
            "application_architecture": "modular_services",
            "interaction_model": ["synchronous_api", "asynchronous_messaging", "asynchronous_events"],
            "execution_model": ["long_running_processes", "on_demand"],
            "deployment_model": ["containers", "serverless_functions_or_managed_tasks"],
            "infrastructure_management": ["managed_container_platform", "provider_managed_runtime"],
            "deployment_topology": "workload_specific_topology",
            "state_management": "externalized_state_with_explicit_ownership",
            "scaling_model": ["horizontal_service_scaling", "elastic_on_demand_scaling"],
        },
        "benefits": [
            "Allows long-running, latency-sensitive, and bursty paths to use different execution models.",
            "Can preserve a stable core while isolating workloads with distinct scaling or failure needs.",
        ],
        "costs": [
            "Combines the operational, observability, contract, and platform overhead of multiple models.",
            "Requires clear placement rules to avoid arbitrary architecture fragmentation.",
        ],
        "risks": [
            "Cross-model integration and state ownership can become difficult to reason about.",
            "The platform surface and team skills may become broader than the workload justifies.",
        ],
        "operational_implications": [
            "Operate a shared contract, tracing, security, and incident model across execution environments.",
        ],
        "migration_implications": [
            "Introduce the second execution model only for a validated workload boundary with an explicit owner.",
        ],
        "assumptions": [
            "At least two workload classes have materially different lifecycle or scaling needs.",
        ],
        "validation_needs": [
            "Compare cross-model latency, failure handling, observability, and operational effort.",
            "Verify state ownership and consistency across execution models.",
        ],
        "decision_conditions": [
            "Prefer only when one execution model cannot satisfy all confirmed workload constraints without unacceptable trade-offs.",
        ],
    },
}


def _unique(values: list[str]) -> list[str]:
    return list(dict.fromkeys(value for value in values if value))


def _driver_refs(answer: dict[str, Any], questionnaire_id: str, questionnaire_version: str) -> list[str]:
    refs = answer.get("source_references") or []
    if refs:
        return _unique([str(ref) for ref in refs])
    return [f"questionnaire:{questionnaire_id}@{questionnaire_version}#{answer.get('question_id', 'unknown')}"]


def _claim(
    answer: dict[str, Any],
    reason: str,
) -> dict[str, Any]:
    return {
        "question_id": str(answer.get("question_id", "unknown")),
        "reason": reason,
        "evidence_refs": _driver_refs(answer, "unknown", "unknown"),
        "evidence_class": answer.get("evidence_class", "unknown"),
    }


def _claim_with_context(
    answer: dict[str, Any],
    reason: str,
    questionnaire_id: str,
    questionnaire_version: str,
    evidence_class: str | None = None,
) -> dict[str, Any]:
    claim = _claim(answer, reason)
    claim["evidence_refs"] = _driver_refs(answer, questionnaire_id, questionnaire_version)
    claim["evidence_class"] = evidence_class or (
        "unknown"
        if answer.get("status") in {"unknown", "needs_clarification", "proposed_extension"}
        else "inferred"
    )
    return claim


def _text(answer: dict[str, Any]) -> str:
    value = answer.get("original_answer", "")
    return value if isinstance(value, str) else str(value)


def _choice(answer: dict[str, Any]) -> str:
    value = answer.get("normalized_value", "")
    return value.lower() if isinstance(value, str) else ""


def _evaluate_requirements(
    candidate_id: str,
    answers: list[dict[str, Any]],
    questionnaire_id: str,
    questionnaire_version: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    satisfied: list[dict[str, Any]] = []
    unsatisfied: list[dict[str, Any]] = []
    conditional: list[dict[str, Any]] = []
    unknown: list[dict[str, Any]] = []

    for answer in answers:
        question_id = answer.get("question_id", "")
        status = answer.get("status", "unknown")
        if status in {"unknown", "needs_clarification", "proposed_extension"} or not _text(answer).strip():
            unknown.append(
                _claim_with_context(
                    answer,
                    "The answer is incomplete or explicitly uncertain; this option cannot claim a requirement outcome.",
                    questionnaire_id,
                    questionnaire_version,
                    evidence_class="unknown",
                )
            )
            continue

        if question_id == "NFR-SCALE-001":
            choice = _choice(answer)
            if choice == "yes" and candidate_id == "event_driven_serverless":
                satisfied.append(
                    _claim_with_context(
                        answer,
                        "The on-demand scaling dimension is structurally aligned with the explicit elastic-scaling driver; scale-out time and capacity remain unmeasured.",
                        questionnaire_id,
                        questionnaire_version,
                    )
                )
            elif choice == "no":
                satisfied.append(
                    _claim_with_context(
                        answer,
                        "The option does not require automatic scale-out for the supplied driver.",
                        questionnaire_id,
                        questionnaire_version,
                    )
                )
            else:
                conditional.append(
                    _claim_with_context(
                        answer,
                        "The scaling model can be configured for this option, but workload boundaries and scale-out behavior require validation.",
                        questionnaire_id,
                        questionnaire_version,
                    )
                )
            continue

        if question_id == "NFR-OPS-001" and re.search(r"independent deployment|independently deployed", _text(answer), re.IGNORECASE):
            if candidate_id == "modular_monolith":
                unsatisfied.append(
                    _claim_with_context(
                        answer,
                        "A single deployment unit does not directly satisfy the explicit independent-deployment driver.",
                        questionnaire_id,
                        questionnaire_version,
                    )
                )
            else:
                satisfied.append(
                    _claim_with_context(
                        answer,
                        "Separate service, event, or workload units structurally support independent deployment; operational readiness remains unvalidated.",
                        questionnaire_id,
                        questionnaire_version,
                    )
                )
            continue

        if question_id == "NFR-INTEGRATION-001":
            satisfied.append(
                _claim_with_context(
                    answer,
                    "The configuration provides explicit API, messaging, or event boundaries for external integration; contract and failure rules remain validation needs.",
                    questionnaire_id,
                    questionnaire_version,
                )
            )
            continue

        if question_id in {"NFR-PERF-001", "NFR-AVAIL-001", "NFR-DATA-001", "NFR-SEC-001", "NFR-COST-001"}:
            conditional.append(
                _claim_with_context(
                    answer,
                    "The configuration can express this driver, but the supplied answer does not establish that the target is met.",
                    questionnaire_id,
                    questionnaire_version,
                )
            )
            continue

        conditional.append(
            _claim_with_context(
                answer,
                "The driver is carried into the option for Human review because no deterministic applicability rule is defined for it.",
                questionnaire_id,
                questionnaire_version,
            )
        )

    return satisfied, unsatisfied, conditional, unknown


def recommend(drivers: dict[str, Any], requested: list[str] | None = None) -> dict[str, Any]:
    questionnaire_id = str(drivers.get("questionnaire_id", ""))
    questionnaire_version = str(drivers.get("questionnaire_version", ""))
    if not questionnaire_id or not questionnaire_version:
        raise ValueError("Normalized drivers must include questionnaire_id and questionnaire_version")
    answers = drivers.get("answers")
    if not isinstance(answers, list):
        raise ValueError("Normalized drivers must include an answers array")

    requested_ids = _unique(requested or list(KNOWN_CANDIDATES.keys()))
    options: list[dict[str, Any]] = []
    exclusions: list[dict[str, Any]] = []
    all_refs = _unique(
        ref
        for answer in answers
        for ref in _driver_refs(answer, questionnaire_id, questionnaire_version)
    )

    for candidate_id in requested_ids:
        candidate = KNOWN_CANDIDATES.get(candidate_id)
        if candidate is None:
            exclusions.append(
                {
                    "candidate_id": candidate_id,
                    "reason": "The candidate is not in the deterministic Phase 2 catalog and was not silently invented.",
                }
            )
            continue

        satisfied, unsatisfied, conditional, unknown = _evaluate_requirements(
            candidate_id,
            answers,
            questionnaire_id,
            questionnaire_version,
        )
        applicability = "conditional" if conditional or unknown or unsatisfied else "applicable"
        options.append(
            {
                "configuration_id": candidate_id,
                "name": candidate["name"],
                "dimensions": candidate["dimensions"],
                "evidence_refs": all_refs,
                "status": "hypothesis",
                "applicability": applicability,
                "requirements_satisfied": satisfied,
                "requirements_unsatisfied": unsatisfied,
                "conditional_requirements": conditional,
                "unknown_requirements": unknown,
                "benefits": candidate["benefits"],
                "costs": candidate["costs"],
                "risks": candidate["risks"],
                "operational_implications": candidate["operational_implications"],
                "migration_implications": candidate["migration_implications"],
                "assumptions": candidate["assumptions"],
                "validation_needs": candidate["validation_needs"],
                "decision_conditions": candidate["decision_conditions"],
                "limitations": [
                    "This is a requirements-driven hypothesis, not an observation of the current code or environment.",
                    "No option is ranked; the Human reviewer must compare the conditions and trade-offs.",
                    "No performance, capacity, cost, or runtime claim is established by this output.",
                ],
            }
        )

    if not options:
        raise ValueError("No known architecture candidates were requested")

    input_status = str(drivers.get("status", "unknown"))
    result_status = "recommendation_ready" if input_status == "normalized" and not drivers.get("unknowns") and not drivers.get("clarifications") else "incomplete_requirements"
    return {
        "recommendation_id": f"ATA-REC-{questionnaire_id}-{questionnaire_version}",
        "status": result_status,
        "questionnaire_id": questionnaire_id,
        "questionnaire_version": questionnaire_version,
        "input_status": input_status,
        "options": options,
        "exclusions": exclusions,
        "decision_gate": {
            "status": "human_decision_required",
            "accepted_configuration_id": None,
            "allowed_statuses": ["proposed", "accepted", "modified", "rejected", "deferred"],
            "code_assessment_allowed": False,
            "runtime_validation_allowed": False,
        },
        "limitations": [
            "The generator uses a fixed provider-neutral candidate catalog and deterministic answer markers.",
            "Free-text semantic interpretation, source-code evidence, runtime evidence, prices, and service limits are not supplied.",
            "The output is a decision-support package and requires an explicit Human architecture decision before later stages.",
        ],
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--drivers", required=True, help="Path to normalized architecture-drivers JSON")
    parser.add_argument(
        "--requested",
        nargs="*",
        help="Candidate IDs to include; omit the flag to include the deterministic catalog",
    )
    parser.add_argument("--output", default="-", help="Output JSON path, or '-' for stdout")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        drivers = json.loads(Path(args.drivers).read_text(encoding="utf-8"))
        result = recommend(drivers, args.requested)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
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
