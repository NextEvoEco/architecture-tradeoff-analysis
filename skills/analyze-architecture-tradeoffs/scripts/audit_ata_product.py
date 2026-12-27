#!/usr/bin/env python3
"""Audit the executable ATA product's local files and schema references."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


REQUIRED_SCRIPTS = [
    "normalize_architecture_drivers.py",
    "capture_questionnaire_session.py",
    "recommend_architecture_options.py",
    "record_architecture_decision.py",
    "discover_source_inventory.py",
    "classify_source_architecture.py",
    "assess_code_architecture.py",
    "model_resource_efficiency.py",
    "compare_architecture_tradeoffs.py",
    "simulate_workload.py",
    "plan_runtime_validation.py",
    "execute_runtime_validation.py",
    "propose_research_extensions.py",
    "execute_research_protocol.py",
    "run_architecture_analysis.py",
    "generate_analysis_report.py",
    "validate_contract.py",
]
REQUIRED_DOCS = ["README.md", "FEATURE.md", "CHANGELOG.md", "docs/input-output-contract.md", "docs/development-roadmap.md", "skills/analyze-architecture-tradeoffs/SKILL.md"]


def _walk_refs(value: Any) -> list[str]:
    refs: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            if key == "$ref" and isinstance(item, str):
                refs.append(item)
            refs.extend(_walk_refs(item))
    elif isinstance(value, list):
        for item in value:
            refs.extend(_walk_refs(item))
    return refs


def audit(repository: str) -> dict[str, Any]:
    root = Path(repository).expanduser().resolve()
    scripts_root = root / "skills/analyze-architecture-tradeoffs/scripts"
    schema_root = root / "schemas"
    checks: list[dict[str, str]] = []
    errors: list[str] = []

    missing_scripts = [name for name in REQUIRED_SCRIPTS if not (scripts_root / name).is_file()]
    checks.append({"check_id": "required_scripts", "status": "failed" if missing_scripts else "passed", "details": "Missing: " + ", ".join(missing_scripts) if missing_scripts else f"Found {len(REQUIRED_SCRIPTS)} required scripts."})
    errors.extend(f"missing script: {name}" for name in missing_scripts)

    compile_errors: list[str] = []
    for path in sorted(scripts_root.glob("*.py")):
        try:
            compile(path.read_text(encoding="utf-8"), str(path), "exec")
        except (OSError, SyntaxError) as exc:
            compile_errors.append(f"{path.name}: {exc}")
    checks.append({"check_id": "python_syntax", "status": "failed" if compile_errors else "passed", "details": "; ".join(compile_errors) if compile_errors else f"Compiled {len(list(scripts_root.glob('*.py')))} Python scripts."})
    errors.extend(compile_errors)

    schema_errors: list[str] = []
    schema_count = 0
    for path in sorted(schema_root.glob("*.schema.json")):
        schema_count += 1
        try:
            document = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            schema_errors.append(f"{path.name}: invalid JSON: {exc}")
            continue
        for reference in _walk_refs(document):
            if reference.startswith("#"):
                continue
            target = (path.parent / reference.split("#", 1)[0]).resolve()
            if not target.is_file():
                schema_errors.append(f"{path.name}: missing local reference {reference}")
    checks.append({"check_id": "schema_catalog", "status": "failed" if schema_errors else "passed", "details": "; ".join(schema_errors) if schema_errors else f"Parsed {schema_count} schemas and resolved local references."})
    errors.extend(schema_errors)

    missing_docs = [name for name in REQUIRED_DOCS if not (root / name).is_file()]
    checks.append({"check_id": "required_documentation", "status": "failed" if missing_docs else "passed", "details": "Missing: " + ", ".join(missing_docs) if missing_docs else f"Found {len(REQUIRED_DOCS)} required documentation files."})
    errors.extend(f"missing documentation: {name}" for name in missing_docs)

    return {
        "status": "failed" if errors else "passed",
        "audit_id": "ATA-AUDIT-local-contracts",
        "repository": str(root),
        "checks": checks,
        "errors": errors,
        "limitations": [
            "This audit checks local files, Python syntax, JSON syntax, and local schema references; it does not replace the full test suite.",
            "It does not inspect external providers, target environments, or benchmark validity.",
        ],
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", default=".", help="ATA repository root")
    parser.add_argument("--output", default="-", help="Audit report path, or '-' for stdout")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = audit(args.repository)
        rendered = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
        if args.output == "-":
            sys.stdout.write(rendered)
        else:
            Path(args.output).write_text(rendered, encoding="utf-8", newline="\n")
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
