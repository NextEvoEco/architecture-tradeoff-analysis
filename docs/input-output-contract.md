# Skill Input / Output Contract

## Input

### Required

- A source repository path or equivalent source bundle.
- The project directory structure, either supplied or discoverable from the repository.
- Dependency definitions discoverable from the repository or supplied separately.
- Available configuration files discoverable from the repository or supplied separately.

### Optional

Architecture documents, Docker/Compose files, Kubernetes manifests, infrastructure-as-code, CI/CD definitions, database schemas, logs, monitoring metrics, benchmark results, pricing, workload profiles, business forecasts, and SLA/SLO requirements.

### Control fields

- `analysis_scope`: paths, components, questions, and requested alternatives.
- `requested_maturity`: `L1`, `L2`, `L3`, or `L4`.
- `authorization.read_only`: defaults to `true`.
- `repository_revision`: branch, tag, commit, or content hash when available.
- `output_directory`: destination for generated artifacts, if the host supports it.

The initial JSON shape is in `schemas/analysis-input.schema.json`.

## Output envelope

Every run returns an analysis envelope containing:

1. `run_metadata`: run ID, timestamp, tool/contract version, repository reference, and highest completed maturity level.
2. `architecture_inventory`: discovered boundaries, components, entry points, flows, dependencies, and deployment units.
3. `baseline_configuration`: current Architecture Configuration and source references.
4. `alternative_configurations`: applicable alternatives, hypotheses, and exclusions.
5. `resource_profiles`: component resources and layer classification.
6. `workload_scenarios`: supported scenarios, parameters, and evidence.
7. `tradeoffs`: dimension-level comparisons with costs, benefits, risks, and conditions.
8. `findings`: stable, traceable material findings.
9. `limitations`: missing evidence, unsupported claims, and maturity boundary.
10. `artifacts`: paths and IDs for generated Markdown/JSON/CSV deliverables.

The initial JSON shape is in `schemas/analysis-output.schema.json`.

## Artifact names

When applicable, use these stable names:

`architecture-inventory.md`, `architecture-classification.md`, `resource-profile.md`, `baseline-architecture.md`, `alternative-architectures.md`, `workload-scenarios.md`, `resource-efficiency-analysis.md`, `architecture-tradeoff-report.md`, `evidence-register.md`, `benchmark-plan.md`, and `analysis-summary.md`.

## Partial results

If only source evidence is available, return the highest supportable L1 result and any clearly labeled L2 assumptions. Do not block the run merely because L3/L4 evidence is absent. Add the missing evidence and validation steps to `limitations` and `benchmark-plan.md`.

## Failure behavior

The Skill should fail clearly when the source boundary is absent, unreadable, or contradictory enough to prevent a meaningful inventory. It should return partial results with explicit unknowns when a specific optional artifact is missing. It must not silently continue with fabricated values.
