---
name: analyze-architecture-tradeoffs
description: Optimize architecture choices from versioned architecture drivers, current code evidence, and authorized runtime evidence. Generate traceable architecture options, preserve Human decisions, assess code alignment, and plan or perform authorized validation.
---

# Analyze Architecture Trade-offs

## Status

This is a read-only Skill contract. Deterministic file-based questionnaire
normalization, a bounded requirements-driven architecture-option generator, a
deterministic Human decision recorder, a read-only source inventory helper, and
a bounded L1 code-assessment helper, a read-only static architecture
classification hook, and a deterministic L2 resource-modeling helper, a
deterministic dimension-level trade-off comparer, a declared L3
simulation helper, an L4 runtime-validation plan helper, and a deferred
research-extension helper and an authorized research replication helper are
available for Phases 1 through 11. The
dependency-free JSON contract validator is also available for generated
artifacts. The canonical questionnaire session helper, controlled
choice-or-text interpretation, and deterministic authorized runtime
execution/measurement helper are also available. Provider/LLM semantic
interpretation and provider adapters are not implemented. The deterministic
`run_architecture_analysis.py` pipeline composes the available stages and
enforces the Human decision gate. Do not imply that deferred capabilities are
available.

## Use this Skill when

- a user wants to choose or optimize an architecture from non-functional requirements, constraints, or quality attributes;
- a user wants to answer a stable architecture-driver questionnaire through conversation or a file;
- a user wants to compare an accepted target architecture with a current codebase;
- a user wants an evidence-backed architecture trade-off report or runtime validation plan.

Do not use generic architecture pros/cons as a substitute for explicit architecture drivers. If neither architecture drivers nor a source boundary is available, ask for one or state that analysis cannot begin.

## Operating contract

1. Operate read-only by default. Do not edit the analyzed repository, deployment configuration, infrastructure, or runtime environment without explicit authorization.
2. Use English for generated artifacts unless the user explicitly requests another output language.
3. Use the versioned canonical question bank. Preserve question IDs and original wording in the session record. Do not silently invent or replace core questions.
4. Accept requirements-only, source-only, or combined analysis contexts. Record the selected or inferred analysis mode.
5. Treat architecture as a composition of independent dimensions. An application architecture, deployment model, and execution model may be combined in one Architecture Configuration.
6. Keep an AI recommendation separate from a Human architecture decision. Do not use a target architecture for code assessment or runtime validation until its decision state is explicit.
7. Preserve a source reference, evidence class, assumptions, limitations, and validation requirement for every material finding.
8. Separate configured capacity, observed usage, measured usage, calculated estimates, simulated outputs, and billing quantities.
9. Never invent resource values, workload parameters, prices, service limits, benchmark results, or precision unsupported by the evidence.
10. Do not force every alternative onto every system. Record an exclusion reason when an alternative is inapplicable.
11. Do not produce a universal single architecture score or unconditional ranking. State the conditions under which one configuration has an advantage and the trade-offs it accepts.

## Inputs

At least one of the following is required:

- a versioned architecture-driver questionnaire answer file or normalized answer set;
- a source repository or equivalent source bundle.

When source is supplied, capture its directory structure, dependency definitions, configuration files, and repository revision when available. Optional evidence includes architecture documents, deployment artifacts, IaC, CI/CD definitions, schemas, logs, metrics, benchmarks, prices, workload profiles, forecasts, SLA/SLO requirements, and an accepted architecture decision.

Capture `analysis_mode`, `analysis_scope`, `requested_maturity` (`L1` to `L4`), output location, authorization, questionnaire/Skill versions, and repository revision when available. The default authorization is read-only. See [input/output contract](../../docs/input-output-contract.md) and `schemas/analysis-input.schema.json`.

## Workflow

### Stage 1 — Architecture-driver elicitation

1. Load the versioned plain-text question bank.
2. Ask canonical questions by stable ID through conversation or accept an answer file.
3. Use only predefined follow-ups unless an extension is explicitly marked as proposed.
4. Preserve original answers, normalized values, units, ranges, priorities, source, ambiguity, clarification history, and questionnaire version.
5. For file-based answers, run the deterministic questionnaire-session helper
   and normalizer described in [`scripts/README.md`](scripts/README.md) and
   produce a normalized architecture-driver JSON artifact. Preserve the
   Markdown source artifact as the human-reviewable input.

### Stage 2 — Architecture recommendation

1. Use architecture drivers and available source context to model applicable Architecture Configurations.
2. Compare options across requirements, performance, scale, cost, complexity, reliability, security, maintainability, observability, migration, and vendor lock-in.
3. Record satisfied and unsatisfied drivers, assumptions, exclusions, risks, and validation needs.
4. For normalized file-based drivers, run the deterministic option generator described in [`scripts/README.md`](scripts/README.md). It provides a bounded provider-neutral catalog and does not rank options.
5. When comparing candidates, run `compare_architecture_tradeoffs.py` against an explicit baseline. It emits dimension-level conditions and exclusions without ranking or accepting an option.
6. Record a reviewer decision with the deterministic decision helper described in [`scripts/README.md`](scripts/README.md). An accepted or modified target may be passed to later assessment stages; proposed, rejected, and deferred decisions remain blocked.

### Stage 3 — Read-only source discovery

1. Require a supplied source repository and read-only authorization.
2. Run the deterministic source inventory helper described in
   [`scripts/README.md`](scripts/README.md).
3. Preserve relative file paths, stable IDs, dependency manifests across
   supported ecosystems, declared dependency names and versions when
   supported, configuration artifacts,
   excluded sensitive/generated paths, and source references.
4. Treat an unknown repository revision, unreadable file, or unsupported
   manifest parser as explicit unknown/limitation output.
5. Run `classify_source_architecture.py` when a source-only static architecture
   view is useful. Treat its marker-derived dimensions as `inferred` or
   `unknown`, not as a complete semantic or runtime classification.
6. Do not execute source code or modify the supplied repository.

### Stage 4 — Code architecture assessment

1. Require a current source repository and an accepted or explicitly supplied target architecture.
2. Run the deterministic `assess_code_architecture.py` helper described in [`scripts/README.md`](scripts/README.md).
3. Compare target dimensions with bounded source markers and classify findings as implemented, partially implemented, missing, conflicting, or unknown.
4. Preserve paths, symbols or marker lines when available, repository revision, evidence classes, assumptions, limitations, and migration implications.
5. Treat marker-derived classifications as static inference and do not claim runtime measurements from them.

### Stage 5 — Runtime validation

1. Define validation or benchmark scenarios for claims that remain unproven.
2. Run the deterministic `plan_runtime_validation.py` helper to require an accepted or modified Human target, a declared environment, comparable functionality/workload/service-quality controls, metrics, acceptance criteria, and reproducible instructions.
3. Treat the generated checks as planned and keep their evidence class `unknown`; explicit execution authorization is preserved but does not execute a target.
4. Execute only through `execute_runtime_validation.py` with an explicit
   execution input, plan authorization, sandbox boundary, and `--execute`
   permission. Label emitted metric records as `measured` only after command
   execution.
5. Produce a runtime validation plan or report and preserve failures, limitations, and billing quantities.

### Stage 6 — Research extensions

1. Transform only explicitly supplied `unknown` or `conflicting` findings into deferred research proposals with stable source references.
2. Preserve the supplied research question, hypothesis, candidate explanations, variables, controls, and metrics without presenting a root cause as established.
3. Use `execute_research_protocol.py` only for a separately authorized,
   sandboxed, reproducible protocol. Keep root-cause claims, autonomous
   architecture decisions, and generalization outside the executor.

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

- **L1 — Requirements and Static Architecture Analysis:** architecture drivers and/or source/configuration discovery and classification.
- **L2 — Resource Estimation and Modeling:** deterministic estimates with declared inputs and assumptions.
- **L3 — Workload Simulation:** reproducible simulation with a declared model.
- **L4 — Empirical Benchmark and Validation:** comparable execution and measured results.

Workflow stage and maturity level are independent. A requirements-only recommendation may be complete for Stage 2 while lacking the source or runtime evidence required for later stages. Label the highest completed maturity level. Missing L3/L4 evidence must not block L1/L2 work, but estimates must not be described as measurements and unexecuted benchmarks must not be described as passed.

## Outputs

Return an output envelope containing architecture drivers, architecture inventory when source exists, baseline and applicable alternatives, Human decision state, code assessment status, resource profiles when supported, workload scenarios, trade-offs, runtime validation status, findings, limitations, and artifact references. Generate the applicable Markdown files named in `docs/input-output-contract.md`; add JSON or CSV where deterministic reuse requires it.

## Human review boundary

Human reviewers own business constraints, important assumptions, authorization, and final architecture decisions. Stop at the recommendation stage until a Human decision is recorded. Stop before modifying a target system or executing a benchmark unless the requested operation is explicitly authorized.

## Deferred implementation

The following are planned but unavailable in this revision:

- provider/LLM semantic answer interpretation beyond the controlled
  choice-or-text boundary;
- full semantic recommendation discovery and broader applicability rules;
- broader language/package/deployment adapters beyond the current inventory
  matrix;
- provider pricing adapters.

Do not claim these capabilities are implemented or validated.
