#!/usr/bin/env python3
"""Run the provider-neutral ATA analysis pipeline.

This orchestrator composes the repository's deterministic helpers. It reads an
analysis manifest, writes only to the declared output directory, validates
contracts between stages, and keeps the Human decision gate explicit. It does
not execute analyzed source, contact external services, accept an architecture,
or claim runtime measurements.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from assess_code_architecture import assess
from capture_questionnaire_session import capture_conversation_session, capture_file_session
from classify_source_architecture import classify
from compare_architecture_tradeoffs import compare
from discover_source_inventory import discover
from execute_runtime_validation import execute
from execute_research_protocol import execute as execute_research
from model_resource_efficiency import model
from normalize_architecture_drivers import ParseError
from plan_runtime_validation import plan
from propose_research_extensions import propose
from record_architecture_decision import record_decision
from recommend_architecture_options import recommend
from simulate_workload import simulate
from validate_contract import validate


CONTRACT_VERSION = "0.3.0"
SKILL_VERSION = "0.3.0"


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _load_json(path: Path, label: str) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"unable to read {label} {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{label} must contain a JSON object: {path}")
    return value


def _resolve(base: Path, value: str) -> Path:
    path = Path(value).expanduser()
    return path if path.is_absolute() else (base / path).resolve()


def _write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def _validation_error(report: dict[str, Any], label: str) -> ValueError:
    details = "; ".join(
        f"{issue['instance_path']}: {issue['message']}"
        for issue in report.get("issues", [])
    )
    return ValueError(f"{label} failed contract validation: {details or 'unknown validation error'}")


def _validate_instance(schema_name: str, value: dict[str, Any], schema_dir: Path, label: str) -> None:
    temp_dir = schema_dir.parent / ".ata-validation-tmp"
    temp_dir.mkdir(parents=True, exist_ok=True)
    temp_path = temp_dir / f"{label.replace(' ', '-').lower()}.json"
    _write_json(temp_path, value)
    try:
        report = validate(schema_dir / schema_name, temp_path)
    finally:
        try:
            temp_path.unlink()
        except OSError:
            pass
    if not report["valid"]:
        raise _validation_error(report, label)


def _relative_or_absolute(path: Path, base: Path) -> str:
    try:
        return path.resolve().relative_to(base.resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def _default_questionnaire(manifest_dir: Path, questionnaire_id: str, questionnaire_version: str) -> Path:
    major_version = questionnaire_version.split(".", 1)[0]
    candidates = [
        manifest_dir / "questionnaires" / f"{questionnaire_id}-v{questionnaire_version}.md",
        manifest_dir / "questionnaires" / f"{questionnaire_id}-v{major_version}.md",
        manifest_dir.parent / "questionnaires" / f"{questionnaire_id}-v{questionnaire_version}.md",
        manifest_dir.parent / "questionnaires" / f"{questionnaire_id}-v{major_version}.md",
        Path.cwd() / "questionnaires" / f"{questionnaire_id}-v{questionnaire_version}.md",
        Path.cwd() / "questionnaires" / f"{questionnaire_id}-v{major_version}.md",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate.resolve()
    raise ValueError(
        "canonical questionnaire was not found; supply architecture_drivers.questionnaire_path "
        f"for {questionnaire_id} {questionnaire_version}"
    )


def _load_drivers(manifest: dict[str, Any], manifest_path: Path, run_id: str, schema_dir: Path) -> tuple[dict[str, Any], dict[str, Any] | None]:
    specification = manifest.get("architecture_drivers")
    if not isinstance(specification, dict):
        return {"status": "not_provided", "answers": []}, None
    questionnaire_id = str(specification.get("questionnaire_id", ""))
    questionnaire_version = str(specification.get("questionnaire_version", ""))
    questionnaire_path = _resolve(manifest_path.parent, specification["questionnaire_path"]) if specification.get("questionnaire_path") else _default_questionnaire(manifest_path.parent, questionnaire_id, questionnaire_version)
    if specification.get("path"):
        answer_path = _resolve(manifest_path.parent, specification["path"])
        if answer_path.suffix.lower() == ".json":
            artifact = _load_json(answer_path, "architecture drivers")
            if "normalized_drivers" in artifact and isinstance(artifact["normalized_drivers"], dict):
                session = artifact
                drivers = artifact["normalized_drivers"]
            else:
                drivers = artifact
                session = None
            _validate_instance("architecture-drivers.schema.json", drivers, schema_dir, "architecture drivers")
            return drivers, session
        session = capture_file_session(
            str(questionnaire_path),
            str(answer_path),
            session_id=f"QSESSION-{run_id}",
        )
        drivers = session["normalized_drivers"]
        _validate_instance("questionnaire-session.schema.json", session, schema_dir, "questionnaire session")
        _validate_instance("architecture-drivers.schema.json", drivers, schema_dir, "architecture drivers")
        return drivers, session

    raw_answers = specification.get("answers")
    if not isinstance(raw_answers, list):
        raise ValueError("architecture_drivers requires path or answers")
    answers: dict[str, dict[str, Any]] = {}
    for index, item in enumerate(raw_answers):
        if not isinstance(item, dict) or not isinstance(item.get("question_id"), str):
            raise ValueError(f"architecture_drivers.answers[{index}] must contain question_id")
        question_id = item["question_id"]
        if question_id in answers:
            raise ValueError(f"duplicate architecture driver answer: {question_id}")
        answers[question_id] = {
            key: value
            for key, value in item.items()
            if key in {"original_answer", "status", "answer_source", "source_references", "clarification_history"}
        }
    session = capture_conversation_session(
        str(questionnaire_path),
        answers,
        session_id=f"QSESSION-{run_id}",
    )
    drivers = session["normalized_drivers"]
    _validate_instance("questionnaire-session.schema.json", session, schema_dir, "questionnaire session")
    _validate_instance("architecture-drivers.schema.json", drivers, schema_dir, "architecture drivers")
    return drivers, session


def _load_decision(manifest: dict[str, Any], manifest_path: Path, recommendation: dict[str, Any] | None, schema_dir: Path) -> dict[str, Any] | None:
    specification = manifest.get("accepted_architecture_decision")
    if not isinstance(specification, dict):
        return None
    if specification.get("path"):
        raw = _load_json(_resolve(manifest_path.parent, specification["path"]), "architecture decision")
    else:
        raw = copy.deepcopy(specification)
    if recommendation is None:
        if "decision_gate" not in raw:
            raise ValueError("an inline architecture decision without a recommendation must be a recorded decision artifact")
        decision = raw
    else:
        decision_input = copy.deepcopy(raw)
        if "selected_configuration_id" not in decision_input and decision_input.get("configuration_id"):
            decision_input["selected_configuration_id"] = decision_input["configuration_id"]
        decision = record_decision(recommendation, decision_input)
    _validate_instance("architecture-decision.schema.json", decision, schema_dir, "architecture decision")
    return decision


def _optional_evidence(manifest: dict[str, Any], manifest_path: Path, kind: str) -> list[tuple[Path, dict[str, Any]]]:
    result: list[tuple[Path, dict[str, Any]]] = []
    for item in manifest.get("optional_evidence", []):
        if isinstance(item, dict) and item.get("kind") == kind and isinstance(item.get("path"), str):
            path = _resolve(manifest_path.parent, item["path"])
            result.append((path, _load_json(path, f"{kind} evidence")))
    return result


def _decision_for_plan(decision: dict[str, Any] | None) -> dict[str, Any]:
    if decision is None:
        return {
            "decision_id": None,
            "status": "unknown",
            "decision_gate": {
                "runtime_validation_allowed": False,
                "accepted_configuration_id": None,
            },
        }
    return decision


def _blocked_code_assessment(reason: str) -> dict[str, Any]:
    return {"status": "blocked_by_decision", "limitations": [reason]}


def _artifact(artifact_id: str, path: Path, output_dir: Path, status: str = "generated") -> dict[str, str]:
    return {
        "artifact_id": artifact_id,
        "path": _relative_or_absolute(path, output_dir),
        "format": "json",
        "status": status,
    }


def run_analysis(input_path: str | Path, output_path: str | Path, run_id: str | None = None) -> dict[str, Any]:
    manifest_path = Path(input_path).expanduser().resolve()
    output_file = Path(output_path).expanduser().resolve()
    output_dir = output_file.parent
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest = _load_json(manifest_path, "analysis input")
    schema_dir = Path(__file__).resolve().parents[3] / "schemas"
    input_report = validate(schema_dir / "analysis-input.schema.json", manifest_path)
    if not input_report["valid"]:
        raise _validation_error(input_report, "analysis input")
    digest = hashlib.sha256(manifest_path.read_bytes()).hexdigest()[:12]
    run_id = run_id or f"ATA-RUN-{digest}"
    started_at = _now()
    scope = manifest.get("analysis_scope", {})
    source_spec = manifest.get("source_repository")
    drivers, session = _load_drivers(manifest, manifest_path, run_id, schema_dir)
    _validate_instance("architecture-drivers.schema.json", drivers, schema_dir, "architecture drivers")

    mode = manifest.get("analysis_mode")
    if not mode:
        mode = "combined" if source_spec and drivers.get("status") != "not_provided" else ("source_only" if source_spec else "requirements_only")
    requested = scope.get("requested_alternatives") if isinstance(scope.get("requested_alternatives"), list) else None
    recommendation = None if drivers.get("status") == "not_provided" else recommend(drivers, requested=requested)
    if recommendation:
        _validate_instance("architecture-recommendation.schema.json", recommendation, schema_dir, "recommendation")
    decision = _load_decision(manifest, manifest_path, recommendation, schema_dir)

    source_inventory: dict[str, Any] | None = None
    architecture_classification: dict[str, Any] | None = None
    source_root: Path | None = None
    revision: str | None = None
    if isinstance(source_spec, dict):
        source_root = _resolve(manifest_path.parent, source_spec["path"])
        revision = source_spec.get("revision")
        source_inventory = discover(
            str(source_root),
            revision=revision,
            include_paths=scope.get("include_paths", []),
            exclude_paths=scope.get("exclude_paths", []),
            output_path=output_dir / "source-inventory.json",
        )
        _validate_instance("source-inventory.schema.json", source_inventory, schema_dir, "source inventory")
        architecture_classification = classify(
            str(source_root),
            revision=revision,
            include_paths=scope.get("include_paths", []),
            exclude_paths=scope.get("exclude_paths", []),
        )
        _validate_instance("architecture-classification.schema.json", architecture_classification, schema_dir, "architecture classification")

    code_assessment: dict[str, Any]
    if source_root is None:
        code_assessment = {"status": "not_requested", "limitations": ["No source repository was supplied."]}
    elif decision is None or decision.get("status") not in {"accepted", "modified"} or not decision.get("decision_gate", {}).get("code_assessment_allowed", False):
        code_assessment = _blocked_code_assessment("Code assessment is blocked until a Human records an accepted or modified target architecture.")
    elif mode in {"source_only", "combined", "code_assessment", "runtime_validation"}:
        code_assessment = assess(
            str(source_root),
            decision,
            revision=revision,
            include_paths=scope.get("include_paths", []),
            exclude_paths=scope.get("exclude_paths", []),
        )
        _validate_instance("code-assessment.schema.json", code_assessment, schema_dir, "code assessment")
    else:
        code_assessment = {"status": "not_requested", "limitations": ["Code assessment was not requested for this analysis mode."]}

    resource_output: dict[str, Any] | None = None
    resource_inputs = _optional_evidence(manifest, manifest_path, "resource_model_input")
    if resource_inputs:
        resource_output = model(resource_inputs[0][1])
        _validate_instance("resource-model.schema.json", resource_output, schema_dir, "resource model")

    simulation_output: dict[str, Any] | None = None
    simulation_inputs = _optional_evidence(manifest, manifest_path, "simulation_input")
    if simulation_inputs:
        simulation_output = simulate(simulation_inputs[0][1])
        _validate_instance("simulation.schema.json", simulation_output, schema_dir, "simulation")

    runtime_input_entries = _optional_evidence(manifest, manifest_path, "runtime_validation_input")
    if runtime_input_entries:
        runtime_input = runtime_input_entries[0][1]
        runtime_input["decision"] = _decision_for_plan(decision)
        runtime_output = plan(runtime_input)
    else:
        runtime_output = plan(
            {
                "plan_id": f"ATA-PLAN-{run_id}",
                "decision": _decision_for_plan(decision),
                "source_references": [str(manifest_path)],
            }
        )
    _validate_instance("runtime-validation-plan.schema.json", runtime_output, schema_dir, "runtime validation plan")
    runtime_report: dict[str, Any] | None = None
    runtime_execution_entries = _optional_evidence(manifest, manifest_path, "runtime_execution_input")
    if runtime_execution_entries:
        execution_input = runtime_execution_entries[0][1]
        authorized_operations = manifest.get("authorization", {}).get("authorized_operations", [])
        explicit_execution = isinstance(authorized_operations, list) and "execute_runtime_validation" in authorized_operations
        runtime_report = execute(runtime_output, execution_input, allow_execution=explicit_execution)
        _validate_instance("runtime-validation-report.schema.json", runtime_report, schema_dir, "runtime validation report")

    research_output: dict[str, Any] | None = None
    research_inputs = _optional_evidence(manifest, manifest_path, "research_extension_input")
    if research_inputs:
        research_output = propose(research_inputs[0][1])
        _validate_instance("research-extension.schema.json", research_output, schema_dir, "research extension")
    research_execution_report: dict[str, Any] | None = None
    research_execution_entries = _optional_evidence(manifest, manifest_path, "research_execution_input")
    if research_execution_entries:
        execution_input = research_execution_entries[0][1]
        authorized_operations = manifest.get("authorization", {}).get("authorized_operations", [])
        explicit_execution = isinstance(authorized_operations, list) and "execute_research_protocol" in authorized_operations
        research_execution_report = execute_research(execution_input, allow_execution=explicit_execution)
        _validate_instance("research-execution-report.schema.json", research_execution_report, schema_dir, "research execution report")

    tradeoff_output: dict[str, Any] | None = None
    tradeoffs: list[dict[str, Any]] = []
    baseline_id = scope.get("baseline_configuration_id")
    if baseline_id is None and decision and decision.get("configuration_id"):
        baseline_id = decision["configuration_id"]
    if recommendation and isinstance(baseline_id, str) and baseline_id:
        tradeoff_output = compare(recommendation, baseline_id, decision=decision)
        tradeoffs = tradeoff_output.get("tradeoffs", [])
        for item in tradeoffs:
            _validate_instance("tradeoff.schema.json", item, schema_dir, "trade-off")

    artifacts: list[dict[str, str]] = []
    if session is not None:
        session_path = output_dir / "questionnaire-session.json"
        _write_json(session_path, session)
        artifacts.append(_artifact("questionnaire-session", session_path, output_dir))
    drivers_path = output_dir / "architecture-drivers.json"
    _write_json(drivers_path, drivers)
    artifacts.append(_artifact("architecture-drivers", drivers_path, output_dir))
    if recommendation:
        recommendation_path = output_dir / "architecture-options.json"
        _write_json(recommendation_path, recommendation)
        artifacts.append(_artifact("architecture-options", recommendation_path, output_dir))
    if decision:
        decision_path = output_dir / "architecture-decision.json"
        _write_json(decision_path, decision)
        artifacts.append(_artifact("architecture-decision", decision_path, output_dir))
    if source_inventory:
        source_path = output_dir / "source-inventory.json"
        _write_json(source_path, source_inventory)
        artifacts.append(_artifact("source-inventory", source_path, output_dir))
    if architecture_classification:
        classification_path = output_dir / "architecture-classification.json"
        _write_json(classification_path, architecture_classification)
        artifacts.append(_artifact("architecture-classification", classification_path, output_dir))
    if code_assessment.get("status") not in {"not_requested"}:
        code_path = output_dir / "code-assessment.json"
        _write_json(code_path, code_assessment)
        artifacts.append(_artifact("code-assessment", code_path, output_dir))
    if resource_output:
        resource_path = output_dir / "resource-model.json"
        _write_json(resource_path, resource_output)
        artifacts.append(_artifact("resource-model", resource_path, output_dir))
    if simulation_output:
        simulation_path = output_dir / "simulation.json"
        _write_json(simulation_path, simulation_output)
        artifacts.append(_artifact("simulation", simulation_path, output_dir))
    if tradeoff_output:
        tradeoff_path = output_dir / "tradeoff-report.json"
        _write_json(tradeoff_path, tradeoff_output)
        artifacts.append(_artifact("tradeoff-report", tradeoff_path, output_dir))
    runtime_path = output_dir / "runtime-validation-plan.json"
    _write_json(runtime_path, runtime_output)
    artifacts.append(_artifact("runtime-validation-plan", runtime_path, output_dir))
    if runtime_report:
        runtime_report_path = output_dir / "runtime-validation-report.json"
        _write_json(runtime_report_path, runtime_report)
        artifacts.append(_artifact("runtime-validation-report", runtime_report_path, output_dir))
    if research_output:
        research_path = output_dir / "research-extension.json"
        _write_json(research_path, research_output)
        artifacts.append(_artifact("research-extension", research_path, output_dir))
    if research_execution_report:
        research_execution_path = output_dir / "research-execution-report.json"
        _write_json(research_execution_path, research_execution_report)
        artifacts.append(_artifact("research-execution-report", research_execution_path, output_dir))

    baseline = code_assessment.get("current_configuration") if code_assessment.get("status") in {"generated", "validated"} else {
        "status": "not_available",
        "limitations": ["A current baseline configuration requires a read-only source assessment or an explicitly supplied baseline."],
    }
    maturity_level = "L3" if simulation_output else ("L2" if resource_output else "L1")
    limitations: list[str] = [
        "This envelope is assembled from deterministic provider-neutral helpers; it does not select or accept an architecture automatically.",
        "Free-text semantic interpretation beyond controlled choice-or-text normalization is not performed.",
    ]
    for artifact in (recommendation, source_inventory, code_assessment, resource_output, simulation_output, runtime_output, research_output):
        if isinstance(artifact, dict):
            values = artifact.get("limitations")
            if isinstance(values, list):
                limitations.extend(str(value) for value in values)
    run_metadata: dict[str, Any] = {
        "run_id": run_id,
        "started_at": started_at,
        "completed_at": _now(),
        "contract_version": manifest.get("contract_version", CONTRACT_VERSION),
        "analysis_mode": mode,
        "skill_version": manifest.get("skill_version", SKILL_VERSION),
        "maturity_level": maturity_level,
    }
    if revision is not None:
        run_metadata["repository_revision"] = revision
    if drivers.get("questionnaire_id") is not None:
        run_metadata["questionnaire_id"] = drivers["questionnaire_id"]
    if drivers.get("questionnaire_version") is not None:
        run_metadata["questionnaire_version"] = drivers["questionnaire_version"]
    output = {
        "run_metadata": run_metadata,
        "architecture_drivers": drivers,
        "architecture_inventory": source_inventory or {
            "status": "not_requested",
            "limitations": ["No source repository was supplied."],
        },
        "baseline_configuration": baseline,
        "alternative_configurations": recommendation.get("options", []) if recommendation else [],
        "architecture_decision": decision or ({
            "status": "proposed",
            "recommendation_id": recommendation["recommendation_id"],
            "limitations": ["Human decision is required before code assessment or runtime validation."],
        } if recommendation else {
            "status": "not_required",
            "limitations": ["No architecture recommendation or Human target decision was supplied."],
        }),
        "code_assessment": code_assessment,
        "resource_profiles": resource_output.get("resource_profiles", []) if resource_output else [],
        "workload_scenarios": resource_output.get("workload_scenarios", []) if resource_output else [],
        "tradeoffs": tradeoffs,
        "runtime_validation": runtime_output,
        "findings": code_assessment.get("findings", []) if isinstance(code_assessment, dict) else [],
        "limitations": sorted(set(limitations)),
        "artifacts": artifacts,
    }
    if simulation_output is not None:
        output["simulation"] = simulation_output
    if research_output is not None:
        output["research_extension"] = research_output
    if architecture_classification is not None:
        output["architecture_classification"] = architecture_classification
    if runtime_report is not None:
        output["runtime_validation_report"] = runtime_report
    if research_execution_report is not None:
        output["research_execution_report"] = research_execution_report
    _validate_instance("analysis-output.schema.json", output, schema_dir, "analysis output")
    _write_json(output_file, output)
    return output


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Analysis manifest JSON path")
    parser.add_argument("--output", default="analysis-output.json", help="Output envelope JSON path")
    parser.add_argument("--run-id", help="Stable caller-supplied run ID")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = run_analysis(args.input, args.output, run_id=args.run_id)
    except (OSError, ParseError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({
        "run_id": result["run_metadata"]["run_id"],
        "analysis_mode": result["run_metadata"]["analysis_mode"],
        "maturity_level": result["run_metadata"]["maturity_level"],
        "status": "generated",
        "artifacts": len(result["artifacts"]),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
