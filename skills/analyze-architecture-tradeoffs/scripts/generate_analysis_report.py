#!/usr/bin/env python3
"""Generate provider-neutral Markdown, CSV, and manifest reports.

The generator is deterministic over an ATA analysis envelope. It presents
options, findings, evidence classes, Human decision state, measured runtime
records, billing quantities, and limitations without scoring or ranking
architectures. It does not call a model, provider API, or analyzed repository.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from validate_contract import validate


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _text(value: Any) -> str:
    if value is None:
        return "unknown"
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value)


def _bullet(values: Iterable[Any], fallback: str = "None supplied.") -> str:
    items = [str(value) for value in values if str(value).strip()]
    return "\n".join(f"- {item}" for item in items) if items else f"- {fallback}"


def _refs(value: Any) -> str:
    if not isinstance(value, list) or not value:
        return "unknown"
    return "; ".join(str(item) for item in value)


def _write_text(path: Path, content: str) -> None:
    path.write_text(content.rstrip() + "\n", encoding="utf-8", newline="\n")


def _write_csv(path: Path, headers: list[str], rows: list[list[Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(headers)
        writer.writerows([[_text(value) for value in row] for row in rows])


def _options_markdown(analysis: dict[str, Any]) -> str:
    options = analysis.get("alternative_configurations", [])
    lines = [
        "# Architecture Options",
        "",
        "These are provider-neutral configurations for Human review. They are not",
        "ranked, scored, accepted, or presented as universal winners.",
        "",
    ]
    if not options:
        lines.append("No architecture options were supplied.")
        return "\n".join(lines)
    for option in options:
        lines.extend([
            f"## {_text(option.get('name', option.get('configuration_id')))}",
            "",
            f"- Configuration ID: `{_text(option.get('configuration_id'))}`",
            f"- Applicability: `{_text(option.get('applicability'))}`",
            f"- Evidence status: `{_text(option.get('status'))}`",
            "",
            "### Dimensions",
            "",
            _bullet(f"`{key}`: {_text(value)}" for key, value in sorted((option.get("dimensions") or {}).items())),
            "",
            "### Benefits",
            "",
            _bullet(option.get("benefits", [])),
            "",
            "### Costs and risks",
            "",
            _bullet(list(option.get("costs", [])) + list(option.get("risks", []))),
            "",
            "### Decision conditions and validation needs",
            "",
            _bullet(list(option.get("decision_conditions", [])) + list(option.get("validation_needs", []))),
            "",
            f"Source references: `{_refs(option.get('evidence_refs'))}`",
            "",
        ])
    return "\n".join(lines)


def _summary_markdown(analysis: dict[str, Any]) -> str:
    metadata = analysis.get("run_metadata", {})
    decision = analysis.get("architecture_decision", {})
    runtime = analysis.get("runtime_validation", {})
    runtime_report = analysis.get("runtime_validation_report", {})
    research_report = analysis.get("research_execution_report", {})
    lines = [
        "# ATA Analysis Summary",
        "",
        "## Run",
        "",
        f"- Run ID: `{_text(metadata.get('run_id'))}`",
        f"- Analysis mode: `{_text(metadata.get('analysis_mode'))}`",
        f"- Highest completed maturity: `{_text(metadata.get('maturity_level'))}`",
        f"- Repository revision: `{_text(metadata.get('repository_revision'))}`",
        "",
        "## Human decision",
        "",
        f"- Status: `{_text(decision.get('status'))}`",
        f"- Configuration: `{_text(decision.get('configuration_id', decision.get('selected_configuration_id')))}`",
        f"- Rationale: {_text(decision.get('rationale'))}",
        "",
        "## Stage status",
        "",
        f"- Source inventory: `{_text(analysis.get('architecture_inventory', {}).get('status'))}`",
        f"- Static classification: `{_text(analysis.get('architecture_classification', {}).get('status'))}`",
        f"- Code assessment: `{_text(analysis.get('code_assessment', {}).get('status'))}`",
        f"- Runtime plan: `{_text(runtime.get('status'))}`",
        f"- Runtime report: `{_text(runtime_report.get('status'))}`",
        f"- Research replication report: `{_text(research_report.get('status'))}`",
        "",
        "## Interpretation boundary",
        "",
        "The report is deterministic and provider-neutral. It does not create a",
        "universal architecture score or ranking. Static classifications are",
        "inferences, simulations are not measurements, and a runtime plan is not",
        "a benchmark result.",
        "",
        "## Limitations",
        "",
        _bullet(analysis.get("limitations", [])),
    ]
    return "\n".join(lines)


def _evidence_markdown(analysis: dict[str, Any]) -> str:
    entries: list[tuple[str, str, str, str]] = []
    drivers = analysis.get("architecture_drivers", {})
    for answer in drivers.get("answers", []) if isinstance(drivers, dict) else []:
        entries.append((
            _text(answer.get("evidence_class")),
            f"question:{_text(answer.get('question_id'))}",
            _text(answer.get("original_answer")),
            _refs(answer.get("source_references")),
        ))
    classification = analysis.get("architecture_classification", {})
    for item in classification.get("classifications", []) if isinstance(classification, dict) else []:
        entries.append((_text(item.get("evidence_class")), f"classification:{_text(item.get('dimension'))}", _text(item.get("value")), _refs(item.get("source_references"))))
    for finding in analysis.get("findings", []):
        entries.append((_text(finding.get("evidence_class")), f"finding:{_text(finding.get('finding_id'))}", _text(finding.get("result")), _refs(finding.get("source_references"))))
    runtime_report = analysis.get("runtime_validation_report", {})
    for metric in runtime_report.get("metric_results", []) if isinstance(runtime_report, dict) else []:
        entries.append((_text(metric.get("evidence_class")), f"criterion:{_text(metric.get('criterion_id'))}", f"{_text(metric.get('status'))}: {_text(metric.get('measured_value'))} {_text(metric.get('measured_unit'))}", _refs(metric.get("source_references"))))
    research_report = analysis.get("research_execution_report", {})
    for observation in research_report.get("observations", []) if isinstance(research_report, dict) else []:
        entries.append((_text(observation.get("evidence_class")), f"research:{_text(observation.get('metric_id'))}", f"{_text(observation.get('value'))} {_text(observation.get('unit'))}", _refs(observation.get("source_references"))))
    lines = [
        "# Evidence Register",
        "",
        "Each entry preserves the primary evidence class from the analysis",
        "envelope. An evidence class is not upgraded by report generation.",
        "",
    ]
    if not entries:
        lines.append("No evidence entries were supplied.")
        return "\n".join(lines)
    for evidence_class, identifier, claim, refs in entries:
        lines.extend([f"## {identifier}", "", f"- Evidence class: `{evidence_class}`", f"- Claim or value: {claim}", f"- Source references: `{refs}`", ""])
    return "\n".join(lines)


def _findings_rows(analysis: dict[str, Any]) -> list[list[Any]]:
    rows = []
    for finding in analysis.get("findings", []):
        rows.append([
            finding.get("finding_id"), finding.get("component_id"), finding.get("architecture_configuration"),
            finding.get("dimension"), finding.get("status"), finding.get("evidence_class"),
            finding.get("target_value"), finding.get("observed_value"), _refs(finding.get("source_references")),
            finding.get("result"), _text(finding.get("required_validation")),
        ])
    return rows


def _runtime_rows(analysis: dict[str, Any]) -> list[list[Any]]:
    report = analysis.get("runtime_validation_report", {})
    rows = []
    if not isinstance(report, dict):
        return rows
    for metric in report.get("metric_results", []):
        rows.append([
            metric.get("criterion_id"), metric.get("metric_id"), metric.get("status"), metric.get("evidence_class"),
            metric.get("measured_value"), metric.get("measured_unit"), metric.get("operator"),
            _text(metric.get("threshold")), _refs(metric.get("source_references")),
        ])
    return rows


def _research_rows(analysis: dict[str, Any]) -> list[list[Any]]:
    report = analysis.get("research_execution_report", {})
    rows = []
    if not isinstance(report, dict):
        return rows
    for observation in report.get("observations", []):
        rows.append([
            observation.get("metric_id"), observation.get("value"), observation.get("unit"),
            observation.get("evidence_class"), _text(observation.get("replication_ids")),
            _refs(observation.get("source_references")),
        ])
    return rows


def generate(analysis: dict[str, Any], output_dir: str | Path) -> dict[str, Any]:
    output_root = Path(output_dir).expanduser().resolve()
    output_root.mkdir(parents=True, exist_ok=True)
    run_id = _text(analysis.get("run_metadata", {}).get("run_id"))
    files: list[dict[str, str]] = []

    def register(artifact_id: str, filename: str, fmt: str) -> Path:
        path = output_root / filename
        files.append({"artifact_id": artifact_id, "path": filename, "format": fmt, "status": "generated"})
        return path

    _write_text(register("analysis-summary", "analysis-summary.md", "markdown"), _summary_markdown(analysis))
    _write_text(register("architecture-options", "architecture-options.md", "markdown"), _options_markdown(analysis))
    _write_text(register("evidence-register", "evidence-register.md", "markdown"), _evidence_markdown(analysis))
    _write_csv(
        register("findings", "findings.csv", "csv"),
        ["finding_id", "component_id", "architecture_configuration", "dimension", "status", "evidence_class", "target_value", "observed_value", "source_references", "result", "required_validation"],
        _findings_rows(analysis),
    )
    _write_csv(
        register("architecture-options-data", "architecture-options.csv", "csv"),
        ["configuration_id", "name", "applicability", "status", "dimensions", "benefits", "costs", "risks", "evidence_refs"],
        [[option.get("configuration_id"), option.get("name"), option.get("applicability"), option.get("status"), _text(option.get("dimensions")), _text(option.get("benefits")), _text(option.get("costs")), _text(option.get("risks")), _refs(option.get("evidence_refs"))] for option in analysis.get("alternative_configurations", [])],
    )
    if "runtime_validation_report" in analysis:
        _write_csv(
            register("runtime-metrics", "runtime-metrics.csv", "csv"),
            ["criterion_id", "metric_id", "status", "evidence_class", "measured_value", "measured_unit", "operator", "threshold", "source_references"],
            _runtime_rows(analysis),
        )
    if "research_execution_report" in analysis:
        _write_csv(
            register("research-observations", "research-observations.csv", "csv"),
            ["metric_id", "value", "unit", "evidence_class", "replication_ids", "source_references"],
            _research_rows(analysis),
        )
    manifest = {
        "status": "generated",
        "report_id": f"ATA-REPORT-{run_id}",
        "source_run_id": run_id,
        "generated_at": _now(),
        "files": files,
        "limitations": [
            "Report generation is deterministic and provider-neutral; it does not add semantic interpretation or evidence.",
            "Markdown and CSV are projections of the source envelope; the source JSON remains canonical.",
        ],
    }
    _write_text(register("report-manifest", "report-manifest.json", "json"), json.dumps(manifest, ensure_ascii=False, indent=2))
    return manifest


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"unable to read analysis output: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError("analysis output must be an object")
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Analysis output envelope JSON path")
    parser.add_argument("--output-dir", required=True, help="Directory for Markdown, CSV, and manifest reports")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        input_path = Path(args.input).expanduser().resolve()
        analysis = _load(input_path)
        schema_dir = Path(__file__).resolve().parents[3] / "schemas"
        report = validate(schema_dir / "analysis-output.schema.json", input_path)
        if not report["valid"]:
            details = "; ".join(item["message"] for item in report["issues"])
            raise ValueError(f"analysis output failed contract validation: {details}")
        manifest = generate(analysis, args.output_dir)
        manifest_path = Path(args.output_dir).expanduser().resolve() / "report-manifest.json"
        manifest_report = validate(schema_dir / "report-manifest.schema.json", manifest_path)
        if not manifest_report["valid"]:
            raise ValueError("generated report manifest failed contract validation")
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({"report_id": manifest["report_id"], "files": len(manifest["files"]), "status": manifest["status"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
