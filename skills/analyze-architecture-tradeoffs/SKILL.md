---
name: analyze-architecture-tradeoffs
description: Analyze an unfamiliar system from source and operational evidence, classify its architecture as a multi-dimensional configuration, model resource efficiency, and compare applicable architecture trade-offs with traceable findings.
---

# Analyze Architecture Trade-offs

## Status

This is the initial, read-only Skill contract. The analysis engine, deterministic calculator, simulator, benchmark runner, and provider adapters are not implemented yet. Do not imply that those capabilities are available.

## Use this Skill when

- a user asks to identify or classify an existing system architecture;
- a user asks for source-driven resource or cost efficiency analysis;
- a user asks to compare a current architecture with applicable alternatives;
- a user needs an evidence-backed architecture trade-off report or benchmark plan.

Do not use generic architecture pros/cons as a substitute for inspecting the target system. If the source boundary is absent, ask for it or state that no analysis can begin.

## Operating contract

1. Operate read-only by default. Do not edit the analyzed repository, deployment configuration, infrastructure, or runtime environment without explicit authorization.
2. Use English for generated artifacts unless the user explicitly requests another output language.
3. Treat the system architecture as a composition of independent dimensions. An application architecture, deployment model, and execution model may be combined in one Architecture Configuration.
4. Preserve a source reference, evidence class, assumptions, limitations, and validation requirement for every material finding.
5. Separate configured capacity, observed usage, measured usage, calculated estimates, simulated outputs, and billing quantities.
6. Never invent resource values, workload parameters, prices, service limits, benchmark results, or precision unsupported by the evidence.
7. Do not force every alternative onto every system. Record an exclusion reason when an alternative is inapplicable.
8. Do not produce a universal single architecture score or unconditional ranking. State the conditions under which one configuration has an advantage and the trade-offs it accepts.

## Inputs

Required inputs are a source repository or source bundle, its directory structure, dependency definitions, and available configuration files. Optional evidence includes architecture documents, deployment artifacts, IaC, CI/CD definitions, schemas, logs, metrics, benchmarks, prices, workload profiles, forecasts, and SLA/SLO requirements.

Capture scope, requested maturity (`L1` to `L4`), repository revision when available, output location, and authorization. The default authorization is read-only. See [input/output contract](../../docs/input-output-contract.md) and `schemas/analysis-input.schema.json`.

## Workflow

Run these phases in order and stop or continue with explicit limitations when evidence is missing:

1. **System discovery** — inventory boundaries, components, entry points, paths, dependencies, flows, external services, and deployment units.
2. **Resource characterization** — identify CPU, memory, GPU, storage, I/O, connections, external calls, token use, lifetime, initialization, duration, concurrency, idle allocation, and state.
3. **Baseline modeling** — create the current Architecture Configuration, resource profiles, lifecycle, workload assumptions, scaling behavior, constraints, bottlenecks, and unknowns.
4. **Alternative modeling** — generate applicable monolithic, modular-monolith, microservices, container, serverless, hybrid, or experimental configurations; document exclusions.
5. **Workload scenarios** — model relevant idle, low, normal, peak, bursty, sustained-high, concurrent, long-running, and failure/recovery conditions with sourced or assumed parameters.
6. **Resource efficiency** — apply deterministic formulas for supported metrics, preserve units and inputs, and state included/excluded cost terms.
7. **Trade-off analysis** — compare efficiency, performance, scalability, cost, complexity, migration, reliability, availability, maintainability, observability, security, lock-in, and failure isolation.
8. **Validation planning** — define tests or benchmarks for claims not established by static evidence or calculation, including environment, metrics, expected results, acceptance criteria, and reproducible instructions.
9. **Report generation** — produce applicable artifacts with stable IDs, evidence register, maturity level, limitations, assumptions, and next steps.

The detailed method is in [analysis-methodology.md](../../docs/analysis-methodology.md). Resource formulas are in [resource-efficiency-model.md](../../docs/resource-efficiency-model.md). Classification rules are in [architecture-classification.md](../../docs/architecture-classification.md).

## Evidence rules

Use exactly one primary class for each material claim:

- `observed` — direct source/configuration/record evidence;
- `inferred` — reasoned from observed evidence;
- `assumed` — supplied or chosen for modeling without confirmation;
- `calculated` — deterministic formula output;
- `simulated` — output of a declared simulation;
- `measured` — actual execution or monitoring result;
- `unknown` — not currently determinable.

Every material finding must include `finding_id`, `component_id`, `architecture_configuration`, `evidence_class`, `source_references`, `analysis_method`, `assumptions`, `result`, `confidence_justification`, `limitations`, and `required_validation`. See [evidence-model.md](../../docs/evidence-model.md) and `schemas/finding.schema.json`.

## Maturity handling

- **L1 — Static Architecture Analysis:** source and configuration discovery/classification.
- **L2 — Resource Estimation and Modeling:** deterministic estimates with declared inputs and assumptions.
- **L3 — Workload Simulation:** reproducible simulation with a declared model.
- **L4 — Empirical Benchmark and Validation:** comparable execution and measured results.

Label the highest completed level. Missing L3/L4 evidence must not block L1/L2 work, but estimates must not be described as measurements and unexecuted benchmarks must not be described as passed.

## Outputs

Return an output envelope containing run metadata, architecture inventory, baseline configuration, applicable alternatives and exclusions, resource profiles, workload scenarios, trade-offs, findings, limitations, and artifact references. Generate the applicable Markdown files named in `docs/input-output-contract.md`; add JSON or CSV where deterministic reuse requires it.

## Human review boundary

Human reviewers own business constraints, important assumptions, authorization for operations, and final architecture decisions. Stop after specification-level planning or report generation when the requested action would modify the target system or execute a benchmark without authorization.

## Deferred implementation

The following are planned but unavailable in this initialization revision:

- repository/language adapters;
- automated architecture inventory;
- deterministic resource and cost calculator;
- simulation engine;
- benchmark executor and measurement capture;
- automated report generator;
- provider pricing adapters.

Do not claim these capabilities are implemented or validated.
