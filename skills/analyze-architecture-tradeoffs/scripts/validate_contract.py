#!/usr/bin/env python3
"""Validate a JSON instance against the repository's local schema subset.

The validator intentionally has no third-party dependency. It supports the
JSON Schema keywords used by ATA contracts, resolves local file references,
and emits stable instance/schema paths for contract diagnostics.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ValidationIssue:
    instance_path: str
    schema_path: str
    message: str

    def as_dict(self) -> dict[str, str]:
        return {
            "instance_path": self.instance_path,
            "schema_path": self.schema_path,
            "message": self.message,
        }


def _type_matches(instance: Any, expected: str) -> bool:
    if expected == "object":
        return isinstance(instance, dict)
    if expected == "array":
        return isinstance(instance, list)
    if expected == "string":
        return isinstance(instance, str)
    if expected == "boolean":
        return isinstance(instance, bool)
    if expected == "number":
        return isinstance(instance, (int, float)) and not isinstance(instance, bool)
    if expected == "integer":
        return isinstance(instance, int) and not isinstance(instance, bool)
    if expected == "null":
        return instance is None
    return True


def _same_value(left: Any, right: Any) -> bool:
    if isinstance(left, bool) or isinstance(right, bool):
        return type(left) is type(right) and left == right
    return left == right


def _join_path(path: str, segment: str) -> str:
    if segment.isdigit():
        return f"{path}[{segment}]"
    return f"{path}.{segment}"


class ContractValidator:
    """Validate ATA's intentionally bounded JSON Schema vocabulary."""

    def __init__(self, schema_root: Path):
        self.schema_root = schema_root.resolve()
        self._schema_cache: dict[Path, dict[str, Any]] = {}

    def _load_schema(self, path: Path) -> dict[str, Any]:
        resolved = path.resolve()
        if resolved not in self._schema_cache:
            try:
                value = json.loads(resolved.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise ValueError(f"unable to read schema {resolved}: {exc}") from exc
            if not isinstance(value, dict):
                raise ValueError(f"schema must contain an object: {resolved}")
            self._schema_cache[resolved] = value
        return self._schema_cache[resolved]

    def validate_file(self, schema_path: str | Path, instance_path: str | Path) -> dict[str, Any]:
        schema_file = Path(schema_path)
        if not schema_file.is_absolute():
            schema_file = schema_file if schema_file.exists() else self.schema_root / schema_file
        instance_file = Path(instance_path)
        try:
            instance = json.loads(instance_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError(f"unable to read instance {instance_file}: {exc}") from exc
        issues: list[ValidationIssue] = []
        self._validate(self._load_schema(schema_file), instance, "$", "#", schema_file.resolve(), issues)
        return {
            "valid": not issues,
            "schema": str(schema_file.resolve()),
            "instance": str(instance_file.resolve()),
            "issues": [issue.as_dict() for issue in issues],
        }

    def _resolve_ref(self, ref: str, current_schema: Path) -> tuple[dict[str, Any], Path, str]:
        reference, _, fragment = ref.partition("#")
        target = current_schema.resolve() if not reference else (current_schema.parent / reference).resolve()
        schema = self._load_schema(target)
        if fragment:
            if not fragment.startswith("/"):
                raise ValueError(f"unsupported schema reference fragment: {ref}")
            value: Any = schema
            for token in fragment[1:].split("/"):
                token = token.replace("~1", "/").replace("~0", "~")
                value = value[token]
            if not isinstance(value, dict):
                raise ValueError(f"referenced schema fragment must be an object: {ref}")
            schema = value
        return schema, target, f"{ref}"

    def _branch_issues(self, schema: dict[str, Any], instance: Any, instance_path: str, schema_path: str, current_schema: Path) -> list[ValidationIssue]:
        branch_issues: list[ValidationIssue] = []
        self._validate(schema, instance, instance_path, schema_path, current_schema, branch_issues)
        return branch_issues

    def _validate(
        self,
        schema: dict[str, Any],
        instance: Any,
        instance_path: str,
        schema_path: str,
        current_schema: Path,
        issues: list[ValidationIssue],
    ) -> None:
        if "$ref" in schema:
            ref_schema, ref_file, ref_label = self._resolve_ref(str(schema["$ref"]), current_schema)
            self._validate(ref_schema, instance, instance_path, f"{schema_path}/$ref({ref_label})", ref_file, issues)

        if "allOf" in schema:
            for index, branch in enumerate(schema["allOf"]):
                self._validate(branch, instance, instance_path, f"{schema_path}/allOf/{index}", current_schema, issues)

        for keyword, minimum_matches in (("anyOf", 1), ("oneOf", 1)):
            if keyword not in schema:
                continue
            branch_results = [
                self._branch_issues(branch, instance, instance_path, f"{schema_path}/{keyword}/{index}", current_schema)
                for index, branch in enumerate(schema[keyword])
            ]
            matches = sum(1 for result in branch_results if not result)
            if keyword == "oneOf" and matches != 1:
                issues.append(ValidationIssue(instance_path, f"{schema_path}/{keyword}", f"expected exactly one matching schema, got {matches}"))
            elif keyword == "anyOf" and matches < minimum_matches:
                issues.append(ValidationIssue(instance_path, f"{schema_path}/{keyword}", "expected at least one matching schema"))

        if "if" in schema:
            if not self._branch_issues(schema["if"], instance, instance_path, f"{schema_path}/if", current_schema):
                if "then" in schema:
                    self._validate(schema["then"], instance, instance_path, f"{schema_path}/then", current_schema, issues)
            elif "else" in schema:
                self._validate(schema["else"], instance, instance_path, f"{schema_path}/else", current_schema, issues)

        if "type" in schema:
            expected_types = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
            if not any(_type_matches(instance, expected) for expected in expected_types):
                issues.append(ValidationIssue(instance_path, f"{schema_path}/type", f"expected type {expected_types}, got {type(instance).__name__}"))
                return

        if "const" in schema and not _same_value(instance, schema["const"]):
            issues.append(ValidationIssue(instance_path, f"{schema_path}/const", f"must equal {schema['const']!r}"))
        if "enum" in schema and not any(_same_value(instance, value) for value in schema["enum"]):
            issues.append(ValidationIssue(instance_path, f"{schema_path}/enum", f"must be one of {schema['enum']!r}"))

        if isinstance(instance, str):
            if "minLength" in schema and len(instance) < schema["minLength"]:
                issues.append(ValidationIssue(instance_path, f"{schema_path}/minLength", f"must contain at least {schema['minLength']} characters"))

        if isinstance(instance, (int, float)) and not isinstance(instance, bool):
            if "minimum" in schema and instance < schema["minimum"]:
                issues.append(ValidationIssue(instance_path, f"{schema_path}/minimum", f"must be >= {schema['minimum']}"))

        if isinstance(instance, list):
            if "minItems" in schema and len(instance) < schema["minItems"]:
                issues.append(ValidationIssue(instance_path, f"{schema_path}/minItems", f"must contain at least {schema['minItems']} items"))
            if "items" in schema and isinstance(schema["items"], dict):
                for index, item in enumerate(instance):
                    self._validate(schema["items"], item, _join_path(instance_path, str(index)), f"{schema_path}/items", current_schema, issues)

        if isinstance(instance, dict):
            required = schema.get("required", [])
            for field in required:
                if field not in instance:
                    issues.append(ValidationIssue(instance_path, f"{schema_path}/required", f"missing required property {field!r}"))
            properties = schema.get("properties", {})
            if schema.get("additionalProperties") is False:
                for field in instance:
                    if field not in properties:
                        issues.append(ValidationIssue(_join_path(instance_path, field), f"{schema_path}/additionalProperties", "property is not allowed"))
            for field, property_schema in properties.items():
                if field in instance:
                    self._validate(property_schema, instance[field], _join_path(instance_path, field), f"{schema_path}/properties/{field}", current_schema, issues)


def validate(schema_path: str | Path, instance_path: str | Path, schema_root: str | Path | None = None) -> dict[str, Any]:
    root = Path(schema_root) if schema_root else Path(schema_path).parent
    return ContractValidator(root).validate_file(schema_path, instance_path)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schema", required=True, help="Schema JSON path or filename under schemas/")
    parser.add_argument("--instance", required=True, help="JSON instance path")
    parser.add_argument("--schema-root", help="Schema directory; defaults to the schema file directory")
    parser.add_argument("--json", action="store_true", help="Emit a machine-readable validation report")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        report = validate(args.schema, args.instance, args.schema_root)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif report["valid"]:
        print(f"valid: {report['instance']} against {report['schema']}")
    else:
        print(f"invalid: {report['instance']} against {report['schema']}", file=sys.stderr)
        for issue in report["issues"]:
            print(f"- {issue['instance_path']}: {issue['message']} ({issue['schema_path']})", file=sys.stderr)
    return 0 if report["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
