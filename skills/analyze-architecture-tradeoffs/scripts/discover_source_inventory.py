#!/usr/bin/env python3
"""Create a deterministic, read-only inventory of a supplied repository.

The helper records paths, file metadata, supported dependency declarations,
configuration artifacts, and stable source references. It does not execute
source files, infer an architecture classification, or modify the supplied
repository.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - only relevant to Python < 3.11
    tomllib = None


IGNORED_DIRECTORIES = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".next",
    "node_modules",
    "vendor",
    "dist",
    "build",
    "coverage",
    "target",
    "bin",
    "obj",
    ".gradle",
    ".terraform",
    ".serverless",
    ".cache",
}
SENSITIVE_NAME = re.compile(
    r"(^|[._-])(env|secret|secrets|credential|credentials|token|password|passwd|private|id_rsa)([._-]|$)",
    re.IGNORECASE,
)
SOURCE_EXTENSIONS = {
    ".c",
    ".cc",
    ".cpp",
    ".cs",
    ".go",
    ".h",
    ".hpp",
    ".java",
    ".js",
    ".jsx",
    ".kt",
    ".php",
    ".py",
    ".rb",
    ".rs",
    ".swift",
    ".ts",
    ".tsx",
}
DOCUMENTATION_EXTENSIONS = {".adoc", ".md", ".rst", ".txt"}
CONFIGURATION_EXTENSIONS = {".conf", ".ini", ".json", ".properties", ".toml", ".xml", ".yaml", ".yml"}
DEPENDENCY_MANIFEST_NAMES = {
    "cargo.toml",
    "composer.json",
    "gemfile",
    "go.mod",
    "package.json",
    "pipfile",
    "poetry.lock",
    "pom.xml",
    "pyproject.toml",
    "requirements.txt",
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "go.sum",
    "gemfile.lock",
    "mix.exs",
    "mix.lock",
    "build.gradle",
    "build.gradle.kts",
    "settings.gradle",
    "settings.gradle.kts",
    "directory.packages.props",
    "terraform.lock.hcl",
    "chart.yaml",
}


def stable_id(prefix: str, *parts: str) -> str:
    payload = "\x1f".join(parts).encode("utf-8")
    return f"{prefix}-{hashlib.sha256(payload).hexdigest()[:16]}"


def relative_path(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


def is_sensitive(path: Path) -> bool:
    return any(SENSITIVE_NAME.search(part) for part in path.parts)


def classify_file(rel_path: str) -> str:
    path = Path(rel_path)
    name = path.name.lower()
    if name in DEPENDENCY_MANIFEST_NAMES or name.endswith(".csproj") or name.startswith("requirements") and name.endswith(".txt"):
        return "dependency_manifest"
    if name.startswith("dockerfile") or name.startswith("docker-compose") or name.startswith("compose."):
        return "deployment_configuration"
    if rel_path.startswith(".github/workflows/") or rel_path.startswith(".gitlab/") or rel_path.startswith(".circleci/") or rel_path.startswith(".buildkite/"):
        return "ci_configuration"
    if name in {
        "makefile", "procfile", "cloudbuild.yaml", "cloudbuild.yml", "serverless.yml",
        "serverless.yaml", "template.yaml", "template.yml", "azure-pipelines.yml",
        ".dockerignore",
    } or path.suffix.lower() in {".tf", ".tf.json"} or any(part.lower() in {"k8s", "kubernetes", "helm", "manifests"} for part in path.parts[:-1]):
        return "deployment_configuration"
    if path.suffix.lower() in SOURCE_EXTENSIONS:
        return "source"
    if path.suffix.lower() in CONFIGURATION_EXTENSIONS:
        return "configuration"
    if path.suffix.lower() in DOCUMENTATION_EXTENSIONS:
        return "documentation"
    return "other"


def parse_requirement_line(line: str) -> tuple[str, str | None] | None:
    value = line.split(" #", 1)[0].strip()
    if not value or value.startswith(("#", "-", "--")):
        return None
    match = re.match(r"([A-Za-z0-9_.-]+)\s*(.*)$", value)
    if not match:
        return None
    name, version = match.groups()
    return name, version or None


def parse_toml_dependency_name(value: str) -> tuple[str, str | None]:
    match = re.match(r"([A-Za-z0-9_.-]+)", value)
    return (match.group(1), value[match.end() :].strip() or None) if match else (value, None)


def parse_dependencies(path: Path, rel_path: str, text: str) -> tuple[list[dict[str, str | None]], list[str]]:
    name = path.name.lower()
    errors: list[str] = []
    parsed: list[tuple[str, str | None, str]] = []

    if name == "package.json" or name == "composer.json":
        try:
            document = json.loads(text)
        except json.JSONDecodeError as exc:
            return [], [f"{rel_path}: unable to parse JSON dependency manifest: {exc.msg}"]
        sections = ["dependencies", "devDependencies", "peerDependencies", "optionalDependencies"]
        if name == "composer.json":
            sections = ["require", "require-dev"]
        ecosystem = "npm" if name == "package.json" else "php"
        for section in sections:
            values = document.get(section, {})
            if isinstance(values, dict):
                for dep_name in sorted(values):
                    declared = values[dep_name]
                    parsed.append((str(dep_name), str(declared) if declared is not None else None, ecosystem))
    elif name.startswith("requirements") and name.endswith(".txt"):
        for line in text.splitlines():
            item = parse_requirement_line(line)
            if item:
                parsed.append((item[0], item[1], "python"))
    elif name == "pyproject.toml" or name == "cargo.toml":
        if tomllib is None:
            return [], [f"{rel_path}: TOML parsing is unavailable in this Python runtime"]
        try:
            document = tomllib.loads(text)
        except tomllib.TOMLDecodeError as exc:
            return [], [f"{rel_path}: unable to parse TOML dependency manifest: {exc}"]
        if name == "pyproject.toml":
            project = document.get("project", {})
            for value in project.get("dependencies", []) if isinstance(project, dict) else []:
                dep_name, declared = parse_toml_dependency_name(str(value))
                parsed.append((dep_name, declared, "python"))
            optional = project.get("optional-dependencies", {}) if isinstance(project, dict) else {}
            if isinstance(optional, dict):
                for values in optional.values():
                    if isinstance(values, list):
                        for value in values:
                            dep_name, declared = parse_toml_dependency_name(str(value))
                            parsed.append((dep_name, declared, "python"))
        else:
            dependencies = document.get("dependencies", {})
            if isinstance(dependencies, dict):
                for dep_name in sorted(dependencies):
                    value = dependencies[dep_name]
                    declared = value if isinstance(value, str) else value.get("version") if isinstance(value, dict) else None
                    parsed.append((str(dep_name), str(declared) if declared is not None else None, "rust"))
    elif name == "package-lock.json":
        try:
            document = json.loads(text)
        except json.JSONDecodeError as exc:
            return [], [f"{rel_path}: unable to parse JSON dependency manifest: {exc.msg}"]
        packages = document.get("packages", {})
        if isinstance(packages, dict):
            for package_path, package in packages.items():
                if not isinstance(package_path, str) or not package_path.startswith("node_modules/") or not isinstance(package, dict):
                    continue
                parsed.append((package_path[len("node_modules/"):], str(package.get("version")) if package.get("version") is not None else None, "npm"))
    elif name in {"pnpm-lock.yaml", "yarn.lock"}:
        for line in text.splitlines():
            match = re.match(r"^\s*['\"]?((?:@[^/]+/)?[^@:'\"\s]+)@([^:'\"\s]+)['\"]?:", line)
            if match:
                parsed.append((match.group(1), match.group(2), "npm"))
    elif name == "go.mod":
        in_require_block = False
        for line in text.splitlines():
            stripped = line.strip()
            if stripped.startswith("require ("):
                in_require_block = True
                continue
            if in_require_block and stripped == ")":
                in_require_block = False
                continue
            if stripped.startswith("require "):
                stripped = stripped[len("require ") :]
            elif not in_require_block:
                continue
            match = re.match(r"([^\s]+)\s+([^\s]+)", stripped)
            if match:
                parsed.append((match.group(1), match.group(2), "go"))
    elif name == "go.sum":
        for line in text.splitlines():
            match = re.match(r"^\s*([^\s]+)\s+([^\s]+)", line)
            if match:
                parsed.append((match.group(1), match.group(2), "go"))
    elif name in {"pom.xml"}:
        for block in re.findall(r"<dependency>(.*?)</dependency>", text, flags=re.IGNORECASE | re.DOTALL):
            group = re.search(r"<groupId>\s*([^<]+)\s*</groupId>", block, flags=re.IGNORECASE)
            artifact = re.search(r"<artifactId>\s*([^<]+)\s*</artifactId>", block, flags=re.IGNORECASE)
            version = re.search(r"<version>\s*([^<]+)\s*</version>", block, flags=re.IGNORECASE)
            if group and artifact:
                parsed.append((f"{group.group(1).strip()}:{artifact.group(1).strip()}", version.group(1).strip() if version else None, "maven"))
    elif name.endswith(".csproj"):
        for match in re.finditer(r"<PackageReference\s+Include=\"([^\"]+)\"(?:\s+Version=\"([^\"]+)\")?", text, flags=re.IGNORECASE):
            parsed.append((match.group(1), match.group(2), "nuget"))
    elif name in {"build.gradle", "build.gradle.kts", "settings.gradle", "settings.gradle.kts"}:
        for match in re.finditer(r"(?:implementation|api|compile|runtimeOnly|testImplementation)\s*[('\"]([^:'\")]+):([^:'\")]+):([^)'\"]+)", text):
            parsed.append((f"{match.group(1)}:{match.group(2)}", match.group(3), "gradle"))
    elif name in {"gemfile", "gemfile.lock"}:
        for match in re.finditer(r"^\s*gem\s+['\"]([^'\"]+)['\"](?:\s*,\s*['\"]([^'\"]+)['\"])?", text, flags=re.IGNORECASE | re.MULTILINE):
            parsed.append((match.group(1), match.group(2), "ruby"))
    elif name in {"mix.exs", "mix.lock"}:
        for match in re.finditer(r"\{\s*:([A-Za-z0-9_-]+)\s*,\s*['\"]([^'\"]+)['\"]", text):
            parsed.append((match.group(1), match.group(2), "elixir"))

    dependencies = [
        {
            "name": dep_name,
            "declared_version": declared,
            "ecosystem": ecosystem,
        }
        for dep_name, declared, ecosystem in sorted(set(parsed), key=lambda item: (item[2], item[0], item[1] or ""))
    ]
    return dependencies, errors


def discover(
    repository: str,
    revision: str | None = None,
    include_paths: list[str] | None = None,
    exclude_paths: list[str] | None = None,
    output_path: Path | None = None,
) -> dict[str, Any]:
    root = Path(repository).expanduser().resolve()
    if not root.is_dir():
        raise ValueError(f"repository is not a directory: {repository}")
    include_paths = [path.replace("\\", "/").strip("/") for path in (include_paths or []) if path.strip("/")]
    exclude_paths = [path.replace("\\", "/").strip("/") for path in (exclude_paths or []) if path.strip("/")]
    files: list[dict[str, Any]] = []
    source_references: dict[tuple[str, int | None, int | None], dict[str, Any]] = {}
    excluded: list[dict[str, str]] = []
    partial = False
    limitations: list[str] = [
        "Discovery records file and declared manifest evidence; it does not infer runtime behavior or architecture classification.",
        "Sensitive filenames and common generated/VCS directories are excluded without reading their contents.",
    ]

    def source_reference(path: str, line_start: int | None = None, line_end: int | None = None) -> str:
        key = (path, line_start, line_end)
        if key not in source_references:
            ref_id = stable_id("SRC", path, str(line_start or ""), str(line_end or ""))
            source_references[key] = {
                "reference_id": ref_id,
                "path": path,
                "line_start": line_start,
                "line_end": line_end,
                "evidence_class": "observed",
            }
        return source_references[key]["reference_id"]

    for current_root, directory_names, file_names in os.walk(root, topdown=True):
        current = Path(current_root)
        directory_names[:] = sorted(directory_names)
        kept_directories: list[str] = []
        for directory_name in directory_names:
            directory_path = current / directory_name
            rel_directory = relative_path(root, directory_path)
            if directory_name.lower() in IGNORED_DIRECTORIES:
                excluded.append({"path": rel_directory, "reason": "ignored_directory"})
            elif any(rel_directory == item or rel_directory.startswith(item + "/") for item in exclude_paths):
                excluded.append({"path": rel_directory, "reason": "scope_exclusion"})
            else:
                kept_directories.append(directory_name)
        directory_names[:] = kept_directories
        for file_name in sorted(file_names):
            path = current / file_name
            rel_path = relative_path(root, path)
            if include_paths and not any(rel_path == item or rel_path.startswith(item.rstrip("/") + "/") for item in include_paths):
                continue
            if any(rel_path == item or rel_path.startswith(item + "/") for item in exclude_paths):
                excluded.append({"path": rel_path, "reason": "scope_exclusion"})
                continue
            if output_path is not None and path.resolve() == output_path:
                excluded.append({"path": rel_path, "reason": "discovery_output"})
                continue
            if is_sensitive(path.relative_to(root)):
                excluded.append({"path": rel_path, "reason": "sensitive_filename"})
                continue
            kind = classify_file(rel_path)
            try:
                data = path.read_bytes()
                content_sha256 = hashlib.sha256(data).hexdigest()
                content_hash_evidence_class = "calculated"
                size_bytes = len(data)
            except OSError as exc:
                partial = True
                content_sha256 = None
                content_hash_evidence_class = "unknown"
                size_bytes = 0
                limitations.append(f"Unable to read {rel_path}: {exc}")
            files.append(
                {
                    "file_id": stable_id("FILE", rel_path),
                    "path": rel_path,
                    "kind": kind,
                    "size_bytes": size_bytes,
                    "content_sha256": content_sha256,
                    "evidence_class": "observed",
                    "content_hash_evidence_class": content_hash_evidence_class,
                    "source_reference_id": source_reference(rel_path),
                }
            )

    files.sort(key=lambda item: item["path"])
    dependencies: list[dict[str, Any]] = []
    configurations: list[dict[str, Any]] = []
    for file_record in files:
        path = file_record["path"]
        kind = file_record["kind"]
        if kind in {"configuration", "deployment_configuration", "ci_configuration", "dependency_manifest"}:
            configurations.append(
                {
                    "configuration_id": stable_id("CFG", path, kind),
                    "path": path,
                    "kind": kind,
                    "source_reference_id": file_record["source_reference_id"],
                    "evidence_class": "observed",
                }
            )
        if kind != "dependency_manifest" or file_record["content_sha256"] is None:
            continue
        manifest_path = root / Path(path)
        try:
            text = manifest_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            limitations.append(f"Unable to parse dependency manifest {path}: {exc}")
            continue
        parsed, errors = parse_dependencies(manifest_path, path, text)
        if errors:
            partial = True
        limitations.extend(errors)
        for item in parsed:
            ref_id = source_reference(path)
            dependencies.append(
                {
                    "dependency_id": stable_id("DEP", item["ecosystem"], item["name"], path, str(item["declared_version"] or "")),
                    "name": item["name"],
                    "ecosystem": item["ecosystem"],
                    "declared_version": item["declared_version"],
                    "manifest_path": path,
                    "source_reference_id": ref_id,
                    "evidence_class": "observed",
                }
            )

    dependencies.sort(key=lambda item: (item["ecosystem"], item["name"], item["manifest_path"]))
    configurations.sort(key=lambda item: item["path"])
    ordered_references = sorted(source_references.values(), key=lambda item: (item["path"], item["line_start"] or 0))
    inventory_id = stable_id("INV", *(item["path"] for item in files))
    return {
        "inventory_id": inventory_id,
        "status": "partial" if partial else "completed",
        "repository": {
            "path": str(root),
            "revision": revision,
            "revision_evidence_class": "observed" if revision else "unknown",
        },
        "scope": {
            "include_paths": include_paths,
            "exclude_paths": exclude_paths,
        },
        "files": files,
        "dependencies": dependencies,
        "configurations": configurations,
        "source_references": ordered_references,
        "excluded_paths": sorted(excluded, key=lambda item: item["path"]),
        "limitations": limitations,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", required=True, help="Repository directory to inspect")
    parser.add_argument("--revision", help="Supplied repository revision; omitted means unknown")
    parser.add_argument("--include", nargs="*", default=[], help="Relative paths to include; omit to scan the repository")
    parser.add_argument("--exclude", nargs="*", default=[], help="Relative paths to exclude")
    parser.add_argument("--output", default="-", help="Output JSON path, or '-' for stdout")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        output_path = Path(args.output).expanduser().resolve() if args.output != "-" else None
        result = discover(args.repository, args.revision, args.include, args.exclude, output_path)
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
