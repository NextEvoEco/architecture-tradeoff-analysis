#!/usr/bin/env python3
"""Create a read-only, provider-neutral static architecture classification.

This hook reuses the bounded marker engine used by the L1 code assessment but
does not require a Human target decision. It is suitable for source-only
inventory review. Every classification is `inferred` when a supported marker
exists and `unknown` when the scan cannot establish a value; it never claims
runtime behavior, capacity, cost, or semantic completeness.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from assess_code_architecture import _classify, _components, _read_scannable_files
from discover_source_inventory import discover, stable_id


def classify(
    repository: str,
    revision: str | None = None,
    include_paths: list[str] | None = None,
    exclude_paths: list[str] | None = None,
) -> dict[str, Any]:
    root = Path(repository).expanduser().resolve()
    inventory = discover(str(root), revision=revision, include_paths=include_paths, exclude_paths=exclude_paths)
    files, references, limitations = _read_scannable_files(root, inventory, revision)
    classifications, dimensions = _classify(files, references, revision)
    components = _components(inventory, references)
    limitations = list(inventory.get("limitations", [])) + limitations + [
        "This classification is derived from deterministic path and content markers; it is not a complete semantic architecture parser.",
        "Static evidence does not establish runtime behavior, capacity, utilization, billing, latency, availability, or benchmark results.",
    ]
    source_references = sorted(references.values(), key=lambda item: (item["path"], item["line_start"] or 0, item["reference_id"]))
    classification_id = stable_id("CLASSIFICATION", inventory["inventory_id"], revision or "unknown")
    return {
        "status": "partial" if inventory["status"] == "partial" else "generated",
        "classification_id": classification_id,
        "maturity_level": "L1",
        "repository": inventory["repository"],
        "components": components,
        "dimensions": dimensions,
        "classifications": classifications,
        "source_references": source_references,
        "limitations": sorted(set(limitations)),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", required=True, help="Repository directory to inspect")
    parser.add_argument("--revision", help="Supplied repository revision")
    parser.add_argument("--include", nargs="*", default=[], help="Relative paths to include")
    parser.add_argument("--exclude", nargs="*", default=[], help="Relative paths to exclude")
    parser.add_argument("--output", default="-", help="Output JSON path, or '-' for stdout")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = classify(args.repository, args.revision, args.include, args.exclude)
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
