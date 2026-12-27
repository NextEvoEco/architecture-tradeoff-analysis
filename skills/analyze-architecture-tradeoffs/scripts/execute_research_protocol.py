#!/usr/bin/env python3
"""Execute an explicitly authorized, sandboxed research replication protocol.

This helper is not a root-cause solver or architecture decision maker. It
repeats one declared argv protocol, captures explicitly emitted measured
observations, and preserves a hard boundary against architecture acceptance and
generalization. The research proposal itself remains unchanged and must be
reviewed separately.
"""

from __future__ import annotations

import argparse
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


def _under_root(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def _bounded(value: str) -> str:
    if len(value.encode("utf-8", errors="replace")) <= MAX_CAPTURE_BYTES:
        return value
    return value.encode("utf-8", errors="replace")[:MAX_CAPTURE_BYTES].decode("utf-8", errors="ignore") + "\n[output truncated]"


def _auth(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise ValueError("authorization must be an object")
    authorized = raw.get("execution_authorized", False)
    refs = raw.get("authorization_references", [])
    if not isinstance(authorized, bool) or not isinstance(refs, list) or not all(isinstance(item, str) and item.strip() for item in refs):
        raise ValueError("authorization fields are invalid")
    if raw.get("modification_allowed", False) is not False:
        raise ValueError("research protocol requires modification_allowed=false")
    if authorized and not refs:
        raise ValueError("authorized research requires authorization references")
    return {"execution_authorized": authorized, "authorization_references": list(refs)}


def _measurements(stdout: str, replication_id: str) -> tuple[list[dict[str, Any]], list[str]]:
    result: list[dict[str, Any]] = []
    limitations: list[str] = []
    for line_number, line in enumerate(stdout.splitlines(), start=1):
        if not line.startswith(MEASUREMENT_PREFIX):
            continue
        try:
            value = json.loads(line[len(MEASUREMENT_PREFIX):].strip())
        except json.JSONDecodeError as exc:
            limitations.append(f"Ignored invalid research measurement at {replication_id}:stdout:{line_number}: {exc.msg}")
            continue
        if not isinstance(value, dict) or not isinstance(value.get("metric_id"), str) or not isinstance(value.get("unit"), str) or "value" not in value:
            limitations.append(f"Ignored incomplete research measurement at {replication_id}:stdout:{line_number}")
            continue
        if isinstance(value["value"], bool) or not isinstance(value["value"], (int, float, str)):
            limitations.append(f"Ignored non-scalar research measurement at {replication_id}:stdout:{line_number}")
            continue
        result.append({
            "metric_id": value["metric_id"],
            "value": value["value"],
            "unit": value["unit"],
            "evidence_class": "measured",
            "source_references": [f"{replication_id}:stdout:{line_number}"],
        })
    return result, limitations


def _report(input_model: dict[str, Any], auth: dict[str, Any], *, status: str, requested: bool, replications: list[dict[str, Any]], limitations: list[str]) -> dict[str, Any]:
    observations: dict[tuple[str, str], dict[str, Any]] = {}
    for replication in replications:
        for metric in replication["measured_metrics"]:
            key = (metric["metric_id"], metric["unit"])
            item = observations.setdefault(key, {
                "metric_id": metric["metric_id"],
                "value": metric["value"],
                "unit": metric["unit"],
                "replication_ids": [],
                "evidence_class": "measured",
                "source_references": [],
            })
            item["replication_ids"].append(replication["replication_id"])
            item["source_references"].extend(metric["source_references"])
    completed = sum(item["status"] == "executed" for item in replications)
    failed = len(replications) - completed
    return {
        "status": status,
        "report_id": f"ATA-RESEARCH-REPORT-{input_model['research_id']}",
        "research_id": input_model["research_id"],
        "extension_id": input_model["extension_id"],
        "proposal_id": input_model["proposal_id"],
        "maturity_level": "research",
        "authorization": {
            "execution_requested": requested,
            "execution_authorized": auth["execution_authorized"],
            "authorization_references": auth["authorization_references"],
            "modification_allowed": False,
            "evidence_class": "observed" if requested else "unknown",
        },
        "replication_plan": {
            "requested_count": input_model["replication_count"],
            "completed_count": completed,
            "failed_count": failed,
            "controls": input_model.get("controls", []),
        },
        "decision_boundary": {
            "autonomous_architecture_decision_allowed": False,
            "architecture_acceptance_allowed": False,
            "root_cause_status": "not_established",
            "generalization_status": "not_attempted",
        },
        "replications": replications,
        "observations": list(observations.values()),
        "source_references": sorted(set(auth["authorization_references"] + [f"research:{input_model['research_id']}"])),
        "limitations": sorted(set(limitations + [
            "Observations are measured only for executed replications and do not establish a root cause.",
            "Replication results do not accept an architecture, establish production behavior, or generalize beyond the declared protocol.",
        ])),
    }


def execute(input_model: dict[str, Any], allow_execution: bool = False) -> dict[str, Any]:
    required = ["research_id", "extension_id", "proposal_id", "sandbox_root", "replication_count", "command"]
    for field in required:
        if field not in input_model:
            raise ValueError(f"missing research execution field: {field}")
    auth = _auth(input_model.get("authorization"))
    if not auth["execution_authorized"]:
        return _report(input_model, auth, status="blocked", requested=False, replications=[], limitations=["Research execution is not explicitly authorized."])
    if not allow_execution:
        return _report(input_model, auth, status="not_executed", requested=True, replications=[], limitations=["Authorization exists, but the caller did not provide the explicit allow_execution flag."])
    root = Path(_string(input_model["sandbox_root"], "sandbox_root")).expanduser().resolve()
    if not root.is_dir():
        raise ValueError("sandbox_root must be an existing directory")
    count = input_model["replication_count"]
    if not isinstance(count, int) or isinstance(count, bool) or count < 1:
        raise ValueError("replication_count must be a positive integer")
    command = input_model["command"]
    if not isinstance(command, dict):
        raise ValueError("command must be an object")
    argv = command.get("argv")
    if not isinstance(argv, list) or not argv or not all(isinstance(item, str) and item for item in argv):
        raise ValueError("command.argv must be a non-empty argv array")
    cwd = Path(command.get("working_directory", str(root))).expanduser().resolve()
    if not cwd.is_dir() or not _under_root(cwd, root):
        raise ValueError("command.working_directory must be inside sandbox_root")
    timeout = float(command.get("timeout_seconds", 60))
    expected = command.get("expected_exit_code", 0)
    if timeout <= 0 or not isinstance(expected, int) or isinstance(expected, bool):
        raise ValueError("command timeout or expected exit code is invalid")
    supplied_environment = command.get("environment", {})
    if not isinstance(supplied_environment, dict) or not all(isinstance(key, str) and isinstance(value, str) for key, value in supplied_environment.items()):
        raise ValueError("command.environment must map strings to strings")
    env = {key: os.environ[key] for key in ("PATH", "SystemRoot", "WINDIR", "TEMP", "TMP") if key in os.environ}
    env.update(supplied_environment)
    replications: list[dict[str, Any]] = []
    limitations: list[str] = []
    for index in range(1, count + 1):
        replication_id = f"{input_model['research_id']}-replication-{index:03d}"
        started = _now()
        start = time.perf_counter()
        status = "executed"
        exit_code: int | None = None
        stdout = ""
        stderr = ""
        try:
            completed = subprocess.run(argv, cwd=str(cwd), env=env, shell=False, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, check=False)
            exit_code = completed.returncode
            stdout = _bounded(completed.stdout or "")
            stderr = _bounded(completed.stderr or "")
            if exit_code != expected:
                status = "failed"
                limitations.append(f"{replication_id} exited with {exit_code}; expected {expected}.")
        except subprocess.TimeoutExpired as exc:
            status = "timed_out"
            stdout = _bounded((exc.stdout or "") if isinstance(exc.stdout, str) else (exc.stdout or b"").decode("utf-8", errors="replace"))
            stderr = _bounded((exc.stderr or "") if isinstance(exc.stderr, str) else (exc.stderr or b"").decode("utf-8", errors="replace"))
            limitations.append(f"{replication_id} exceeded its timeout of {timeout} seconds.")
        except OSError as exc:
            status = "failed"
            stderr = str(exc)
            limitations.append(f"{replication_id} could not be started: {exc}")
        metrics, metric_limitations = _measurements(stdout, replication_id)
        limitations.extend(metric_limitations)
        replications.append({
            "replication_id": replication_id,
            "replication_index": index,
            "status": status,
            "started_at": started,
            "completed_at": _now(),
            "exit_code": exit_code,
            "duration_ms": round((time.perf_counter() - start) * 1000, 3),
            "stdout": stdout,
            "stderr": stderr,
            "measured_metrics": metrics,
            "source_references": [f"research:{input_model['research_id']}", f"replication:{replication_id}"],
            "limitations": metric_limitations,
        })
    status = "failed" if any(item["status"] in {"failed", "timed_out"} for item in replications) else "executed"
    if status == "executed" and any(not item["measured_metrics"] for item in replications):
        status = "partial"
    return _report(input_model, auth, status=status, requested=True, replications=replications, limitations=limitations)


def _load(path: str) -> dict[str, Any]:
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"unable to read research execution input: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError("research execution input must be an object")
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Research execution input JSON path")
    parser.add_argument("--output", default="-", help="Research execution report path, or '-' for stdout")
    parser.add_argument("--execute", action="store_true", help="Explicitly permit authorized replications to execute")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        report = execute(_load(args.input), allow_execution=args.execute)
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
