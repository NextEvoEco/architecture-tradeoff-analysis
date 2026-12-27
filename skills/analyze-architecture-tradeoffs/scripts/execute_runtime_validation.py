#!/usr/bin/env python3
"""Execute an explicitly authorized runtime-validation plan in a sandbox.

The executor is intentionally conservative: it uses argv lists with
``shell=False``, requires a declared sandbox working directory, requires both
plan and execution authorization plus an explicit caller flag, and never
modifies the analyzed repository. It captures only wall-clock duration,
process status, and measurement records explicitly emitted by the command
using the ``ATA_MEASUREMENT_JSON:`` prefix. Billing quantities remain a
separate supplied layer and are never calculated here.
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


MEASUREMENT_PREFIX = "ATA_MEASUREMENT_JSON:"
MAX_CAPTURE_BYTES = 64 * 1024


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _string(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value


def _bounded_output(value: str) -> str:
    if len(value.encode("utf-8", errors="replace")) <= MAX_CAPTURE_BYTES:
        return value
    encoded = value.encode("utf-8", errors="replace")[:MAX_CAPTURE_BYTES]
    return encoded.decode("utf-8", errors="ignore") + "\n[output truncated]"


def _under_root(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def _authorization(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise ValueError("authorization must be an object")
    authorized = raw.get("execution_authorized", False)
    references = raw.get("authorization_references", [])
    modification_allowed = raw.get("modification_allowed", False)
    if not isinstance(authorized, bool):
        raise ValueError("authorization.execution_authorized must be boolean")
    if not isinstance(references, list) or not all(isinstance(item, str) and item.strip() for item in references):
        raise ValueError("authorization.authorization_references must be an array of non-empty strings")
    if modification_allowed is not False:
        raise ValueError("runtime executor requires modification_allowed=false")
    if authorized and not references:
        raise ValueError("authorized execution requires authorization references")
    return {
        "execution_authorized": authorized,
        "authorization_references": list(references),
        "modification_allowed": False,
    }


def _parse_measurements(stdout: str, run_reference: str) -> tuple[list[dict[str, Any]], list[str]]:
    metrics: list[dict[str, Any]] = []
    limitations: list[str] = []
    for line_number, line in enumerate(stdout.splitlines(), start=1):
        if not line.startswith(MEASUREMENT_PREFIX):
            continue
        raw = line[len(MEASUREMENT_PREFIX):].strip()
        try:
            value = json.loads(raw)
        except json.JSONDecodeError as exc:
            limitations.append(f"Ignored invalid measurement JSON at {run_reference}:stdout:{line_number}: {exc.msg}")
            continue
        if not isinstance(value, dict) or not isinstance(value.get("metric_id"), str) or "value" not in value or not isinstance(value.get("unit"), str):
            limitations.append(f"Ignored incomplete measurement JSON at {run_reference}:stdout:{line_number}")
            continue
        metric_value = value["value"]
        if isinstance(metric_value, bool) or not isinstance(metric_value, (int, float, str)):
            limitations.append(f"Ignored non-scalar measurement JSON at {run_reference}:stdout:{line_number}")
            continue
        metrics.append({
            "metric_id": value["metric_id"],
            "value": metric_value,
            "unit": value["unit"],
            "evidence_class": "measured",
            "source_references": [f"{run_reference}:stdout:{line_number}"],
        })
    return metrics, limitations


def _numeric(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _satisfies(measured: float, operator: str, threshold: float) -> bool:
    return {
        "<": measured < threshold,
        "<=": measured <= threshold,
        "=": measured == threshold,
        ">=": measured >= threshold,
        ">": measured > threshold,
    }[operator]


def _metric_results(plan: dict[str, Any], runs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    measured: dict[str, dict[str, Any]] = {}
    for run in runs:
        for metric in run["measured_metrics"]:
            measured.setdefault(metric["metric_id"], metric)
    results: list[dict[str, Any]] = []
    for criterion in plan.get("acceptance_criteria", []):
        metric = measured.get(criterion["metric_id"])
        threshold = criterion["threshold"]
        limitations: list[str] = []
        if metric is None:
            status = "unknown"
            evidence_class = "unknown"
            value = None
            unit = None
            limitations.append("No measured value was emitted for this metric.")
        elif metric["unit"] != threshold["unit"]:
            status = "unknown"
            evidence_class = "unknown"
            value = metric["value"]
            unit = metric["unit"]
            limitations.append("Measured and threshold units differ; no implicit conversion was applied.")
        else:
            measured_number = _numeric(metric["value"])
            threshold_number = _numeric(threshold["value"])
            if measured_number is None or threshold_number is None:
                status = "unknown"
                evidence_class = "unknown"
                limitations.append("Measured value or threshold is not numeric; no comparison was fabricated.")
            else:
                status = "passed" if _satisfies(measured_number, criterion["operator"], threshold_number) else "failed"
                evidence_class = "measured"
            value = metric["value"]
            unit = metric["unit"]
        results.append({
            "criterion_id": criterion["criterion_id"],
            "metric_id": criterion["metric_id"],
            "operator": criterion["operator"],
            "threshold": copy.deepcopy(threshold),
            "measured_value": value,
            "measured_unit": unit,
            "status": status,
            "evidence_class": evidence_class,
            "source_references": sorted(set((metric or {}).get("source_references", []) + [str(criterion.get("source_references", ["unknown"])[0])])),
            "limitations": limitations,
        })
    return results


def _report(
    plan: dict[str, Any],
    execution: dict[str, Any],
    authorization: dict[str, Any],
    *,
    status: str,
    execution_requested: bool,
    runs: list[dict[str, Any]],
    limitations: list[str],
) -> dict[str, Any]:
    metric_results = _metric_results(plan, runs)
    passed = sum(item["status"] == "passed" for item in metric_results)
    failed = sum(item["status"] == "failed" for item in metric_results)
    unknown = sum(item["status"] == "unknown" for item in metric_results)
    acceptance_status = "failed" if failed else ("unknown" if unknown or not metric_results else "passed")
    source_references = sorted(set(plan.get("source_references", []) + authorization["authorization_references"] + [f"execution:{execution['execution_id']}"]))
    billing_quantities = []
    for item in execution.get("billing_quantities", []):
        billing_quantities.append({
            "quantity_id": item["quantity_id"],
            "name": item["name"],
            "value": item["value"],
            "unit": item["unit"],
            "quantity_class": "billing",
            "evidence_class": item["evidence_class"],
            "source_references": item["source_references"],
        })
    return {
        "status": status,
        "report_id": f"ATA-REPORT-{execution['execution_id']}",
        "plan_id": plan["plan_id"],
        "maturity_level": "L4",
        "authorization": {
            "execution_requested": execution_requested,
            "execution_authorized": authorization["execution_authorized"],
            "authorization_references": authorization["authorization_references"],
            "modification_allowed": False,
            "evidence_class": "observed" if execution_requested else "unknown",
        },
        "environment": copy.deepcopy(plan.get("environment")),
        "runs": runs,
        "metric_results": metric_results,
        "billing_quantities": billing_quantities,
        "acceptance_summary": {
            "status": acceptance_status,
            "passed_count": passed,
            "failed_count": failed,
            "unknown_count": unknown,
        },
        "source_references": source_references,
        "limitations": sorted(set(limitations + [
            "Wall-clock duration and emitted metric records are measured only for commands actually executed by this process.",
            "Billing quantities are preserved as a separate supplied layer; no provider pricing or billing calculation was performed.",
            "A passed acceptance criterion does not establish a universal architecture ranking or production capacity.",
        ])),
    }


def execute(plan: dict[str, Any], execution: dict[str, Any], allow_execution: bool = False) -> dict[str, Any]:
    plan_id = _string(plan.get("plan_id"), "plan.plan_id")
    execution_id = _string(execution.get("execution_id"), "execution.execution_id")
    authorization = _authorization(execution.get("authorization"))
    if plan.get("status") != "planned":
        return _report(plan, execution, authorization, status="blocked", execution_requested=False, runs=[], limitations=["The runtime plan is not in planned status; no command was executed."])
    if not plan.get("execution_boundary", {}).get("execution_authorized", False):
        return _report(plan, execution, authorization, status="blocked", execution_requested=False, runs=[], limitations=["The runtime plan does not authorize execution."])
    if not authorization["execution_authorized"]:
        return _report(plan, execution, authorization, status="blocked", execution_requested=False, runs=[], limitations=["Execution input is not explicitly authorized."])
    if not allow_execution:
        return _report(plan, execution, authorization, status="not_executed", execution_requested=True, runs=[], limitations=["Execution authorization exists, but the caller did not provide the explicit allow_execution flag."])

    sandbox_root = Path(_string(execution.get("sandbox_root"), "execution.sandbox_root")).expanduser().resolve()
    if not sandbox_root.is_dir():
        raise ValueError("execution.sandbox_root must be an existing directory")
    commands = execution.get("commands")
    if not isinstance(commands, list) or not commands:
        raise ValueError("execution.commands must be a non-empty array")
    runs: list[dict[str, Any]] = []
    limitations: list[str] = []
    for command in commands:
        if not isinstance(command, dict):
            raise ValueError("each execution command must be an object")
        command_id = _string(command.get("command_id"), "command.command_id")
        scenario_id = _string(command.get("scenario_id"), "command.scenario_id")
        argv = command.get("argv")
        if not isinstance(argv, list) or not argv or not all(isinstance(item, str) and item for item in argv):
            raise ValueError(f"{command_id}.argv must be a non-empty argv array")
        working_directory = Path(command.get("working_directory", str(sandbox_root))).expanduser().resolve()
        if not _under_root(working_directory, sandbox_root) or not working_directory.is_dir():
            raise ValueError(f"{command_id}.working_directory must be an existing directory within sandbox_root")
        timeout_seconds = float(command.get("timeout_seconds", 60))
        if timeout_seconds <= 0:
            raise ValueError(f"{command_id}.timeout_seconds must be positive")
        expected_exit_code = command.get("expected_exit_code", 0)
        if not isinstance(expected_exit_code, int) or isinstance(expected_exit_code, bool):
            raise ValueError(f"{command_id}.expected_exit_code must be an integer")
        supplied_environment = command.get("environment", {})
        if not isinstance(supplied_environment, dict) or not all(isinstance(key, str) and isinstance(value, str) for key, value in supplied_environment.items()):
            raise ValueError(f"{command_id}.environment must map strings to strings")
        safe_environment = {key: os.environ[key] for key in ("PATH", "SystemRoot", "WINDIR", "TEMP", "TMP") if key in os.environ}
        safe_environment.update(supplied_environment)
        run_id = f"{execution_id}-{command_id}"
        started_at = _now()
        start = time.perf_counter()
        status = "executed"
        exit_code: int | None = None
        stdout = ""
        stderr = ""
        try:
            completed = subprocess.run(
                argv,
                cwd=str(working_directory),
                env=safe_environment,
                shell=False,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout_seconds,
                check=False,
            )
            exit_code = completed.returncode
            stdout = _bounded_output(completed.stdout or "")
            stderr = _bounded_output(completed.stderr or "")
            if exit_code != expected_exit_code:
                status = "failed"
                limitations.append(f"{command_id} exited with {exit_code}; expected {expected_exit_code}.")
        except subprocess.TimeoutExpired as exc:
            status = "timed_out"
            stdout = _bounded_output((exc.stdout or "") if isinstance(exc.stdout, str) else (exc.stdout or b"").decode("utf-8", errors="replace"))
            stderr = _bounded_output((exc.stderr or "") if isinstance(exc.stderr, str) else (exc.stderr or b"").decode("utf-8", errors="replace"))
            limitations.append(f"{command_id} exceeded its timeout of {timeout_seconds} seconds.")
        except OSError as exc:
            status = "failed"
            stderr = str(exc)
            limitations.append(f"{command_id} could not be started: {exc}")
        duration_ms = round((time.perf_counter() - start) * 1000, 3)
        measured_metrics, measurement_limitations = _parse_measurements(stdout, f"run:{run_id}")
        limitations.extend(measurement_limitations)
        runs.append({
            "run_id": run_id,
            "command_id": command_id,
            "scenario_id": scenario_id,
            "status": status,
            "started_at": started_at,
            "completed_at": _now(),
            "exit_code": exit_code,
            "duration_ms": duration_ms,
            "stdout": stdout,
            "stderr": stderr,
            "measured_metrics": measured_metrics,
            "source_references": [f"execution:{execution_id}", f"command:{command_id}"],
            "limitations": measurement_limitations,
        })
    overall_status = "failed" if any(run["status"] in {"failed", "timed_out"} for run in runs) else "executed"
    metric_results = _metric_results(plan, runs)
    if overall_status == "executed" and any(item["status"] == "unknown" for item in metric_results):
        overall_status = "partial"
    return _report(plan, execution, authorization, status=overall_status, execution_requested=True, runs=runs, limitations=limitations)


def _load(path: str, label: str) -> dict[str, Any]:
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"unable to read {label}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be an object")
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", required=True, help="Runtime-validation plan JSON path")
    parser.add_argument("--input", required=True, help="Runtime-execution input JSON path")
    parser.add_argument("--output", default="-", help="Runtime-validation report output path, or '-' for stdout")
    parser.add_argument("--execute", action="store_true", help="Explicitly permit authorized commands to execute")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        plan_model = _load(args.plan, "runtime-validation plan")
        execution_model = _load(args.input, "runtime-execution input")
        report = execute(plan_model, execution_model, allow_execution=args.execute)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output == "-":
        sys.stdout.write(rendered)
    else:
        Path(args.output).write_text(rendered, encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
