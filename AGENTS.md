# Agent Guidance

## Project state

This repository defines the ATA skill before implementing its analysis engine. Treat the specification as the source of truth for subsequent implementation work.

## Required behavior

- Use English for repository documentation, rules, schemas, templates, and Skill instructions.
- Keep the Skill language-, framework-, cloud-provider-, and AI-model-agnostic.
- Treat architecture as a composition of independent dimensions. Do not use Monolithic, Microservices, Container, and Serverless as mutually exclusive values of one dimension.
- Keep configured capacity, observed usage, measured usage, and billing quantities separate.
- Classify each material claim as `observed`, `inferred`, `assumed`, `calculated`, `simulated`, `measured`, or `unknown`.
- Preserve file paths, symbols, line ranges when available, and repository revision in source references.
- Use deterministic code for formulas, unit conversion, schema validation, and reproducible data processing. Use AI for semantic interpretation, discovery, hypotheses, and narrative synthesis.
- Do not create a universal architecture ranking or claim an unexecuted benchmark passed.
- Do not invent resource values, workload parameters, prices, or external-service limits. Mark missing information as `unknown` or state it as an explicit assumption.
- Do not modify an analyzed repository, deployment environment, or external service unless the user explicitly authorizes that operation.

## Change discipline

Specification changes must update the relevant document, schema, example, acceptance criterion, or test-plan entry. Keep identifiers stable when possible and document breaking changes in `CHANGELOG.md`.

Before implementation work, validate Markdown links, JSON syntax/schema fixtures, and `git diff --check`. Before declaring a capability validated, cite a concrete check and its result.

## Review gate

The initialization phase ends at human review. Do not implement the analysis engine, run benchmarks against target systems, create a remote repository, commit, or push without explicit scope approval.
