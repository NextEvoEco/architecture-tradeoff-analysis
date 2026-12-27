# Skill Input / Output Contract

## Input

### Required analysis context

At least one of the following must be supplied:

- architecture drivers from the versioned questionnaire or an equivalent requirements file;
- a source repository path or equivalent source bundle.

When a source repository is supplied, the project directory structure, dependency definitions, and available configuration files must be discoverable from the repository or supplied separately. They are not required for a requirements-only run.

The input mode must be one of `requirements_only`, `source_only`, `combined`, `code_assessment`, or `runtime_validation`. If omitted, the Skill infers the narrowest mode supported by the supplied context and records that inference.

### Architecture drivers

Architecture drivers may be supplied as a plain-text answer file or as normalized answer objects. The questionnaire ID and version are required. Each answer preserves the canonical question ID, original answer, normalized value when available, source, ambiguity, and clarification history.

The canonical question bank is stored as a versioned, reviewable text artifact. The LLM may explain a question or select a predefined follow-up, but it must not silently replace a canonical question with an invented question.

### Optional evidence

Architecture documents, Docker/Compose files, Kubernetes manifests, infrastructure-as-code, CI/CD definitions, database schemas, logs, monitoring metrics, benchmark results, pricing, workload profiles, business forecasts, SLA/SLO requirements, and an accepted or proposed architecture decision may be supplied.

### Control fields

- `analysis_mode`: requirements-only, source-only, combined, code assessment, or runtime validation.
- `analysis_scope`: paths, components, questions, and requested alternatives.
- `architecture_drivers`: questionnaire ID/version and answer file or normalized answers.
- `accepted_architecture_decision`: optional target configuration and Human decision state for code assessment or runtime validation.
- `requested_maturity`: `L1`, `L2`, `L3`, or `L4`.
- `authorization.read_only`: defaults to `true`.
- `repository_revision`: branch, tag, commit, or content hash when available.
- `output_directory`: destination for generated artifacts, if the host supports it.

The initial JSON shape is in `schemas/analysis-input.schema.json`.

## Output envelope

Every run returns an analysis envelope containing:

1. `run_metadata`: run ID, timestamp, tool/contract version, analysis mode, repository reference, and highest completed maturity level.
2. `architecture_drivers`: questionnaire metadata, normalized answers, unknowns, and clarification items.
3. `architecture_inventory`: discovered boundaries, components, entry points, flows, dependencies, and deployment units when source evidence exists.
4. `architecture_classification`: optional bounded L1 static dimensions and component boundaries derived from source markers.
5. `baseline_configuration`: current or supplied Architecture Configuration and source references when available.
6. `alternative_configurations`: applicable alternatives, hypotheses, and exclusions.
7. `architecture_decision`: proposed, accepted, modified, rejected, or deferred Human decision state.
8. `code_assessment`: comparison of the accepted target with the current code, or an explicit unavailable/not-requested status.
9. `resource_profiles`: component resources and layer classification when inputs support them.
10. `workload_scenarios`: supported scenarios, parameters, and evidence.
11. `tradeoffs`: dimension-level comparisons with costs, benefits, risks, and conditions.
12. `runtime_validation`: validation plan or executed checks with authorization and measurement status.
13. `findings`: stable, traceable material findings.
14. `limitations`: missing evidence, unsupported claims, and maturity boundary.
15. `artifacts`: paths and IDs for generated Markdown/JSON/CSV deliverables.

The initial JSON shape is in `schemas/analysis-output.schema.json`.

### Executable pipeline envelope

The deterministic `run_architecture_analysis.py` orchestrator accepts an
`analysis-input.schema.json` manifest and emits the output envelope after
validating each generated stage artifact. It resolves manifest-relative paths,
normalizes the canonical questionnaire, creates a recommendation, records an
optional Human decision, and runs only the stages opened by that decision. A
requirements-only run returns a valid partial envelope with a proposed
decision and a blocked runtime-validation plan. Source assessment is read-only;
runtime validation remains a plan until a separate authorized executor records
measurements.

### Provider-neutral report projection

The deterministic `generate_analysis_report.py` helper consumes a validated
analysis envelope and emits Markdown summaries, a traceable evidence register,
CSV projections for options, findings, and runtime criteria, and a
`report-manifest.schema.json` manifest. The source analysis JSON remains
canonical. Report generation does not rank options, change evidence classes,
interpret free text, or add provider pricing claims.

### Contract validation

Generated JSON artifacts should be validated before they are published or
passed to a later stage. The repository provides the dependency-free
`validate_contract.py` helper for the JSON Schema vocabulary used by ATA. It
resolves local file references, evaluates required properties, enumerations,
conditionals, and alternatives, and can emit stable JSON diagnostics with
`--json`. The validator is intentionally bounded; it does not claim full JSON
Schema draft coverage.

### Questionnaire session artifact

The deterministic `capture_questionnaire_session.py` helper emits a
`questionnaire-session.schema.json` artifact. It records the questionnaire and
session versions, canonical question wording and line, original answer,
controlled normalized value, answer source, evidence class, ambiguity,
clarification history, and source references. Its nested `normalized_drivers`
object uses the same `architecture-drivers.schema.json` contract as the file
normalizer. A session is `incomplete` when an answer is unknown or requires
clarification. The helper does not infer semantic requirements or invent
follow-up questions.

### Phase 3 source inventory artifact

The deterministic source discovery helper may emit a standalone
`source-inventory.schema.json` artifact. It records the supplied repository
path and revision state, relative file inventory, stable file IDs, calculated
content hashes, supported declared dependency entries, configuration artifacts,
source references, explicit exclusions, and limitations. It is read-only
metadata discovery, not architecture classification or code conformity
assessment. Sensitive filenames and common generated/VCS directories are
excluded without reading their contents.

### Static architecture classification artifact

The read-only `classify_source_architecture.py` hook emits an
`architecture-classification.schema.json` artifact at L1. It reuses bounded
marker rules to classify application, interaction, execution, deployment,
infrastructure, topology, state, and scaling dimensions. Each value is
`inferred` only when a supported marker is present; otherwise it is `unknown`.
The artifact is a static hypothesis and does not establish runtime behavior.

### Phase 2 recommendation artifact

The bounded Phase 2 helper may emit a standalone
`architecture-recommendation.schema.json` result before a full analysis
envelope is available. It contains the normalized questionnaire identity,
independent Architecture Configurations, requirement claims, exclusions,
trade-offs, validation needs, limitations, and a `human_decision_required`
gate. It must not contain an accepted configuration unless a Human decision is
supplied separately.

The deterministic `record_architecture_decision.py` helper consumes that
recommendation and a separate Human decision object. It emits an
`architecture-decision.schema.json` artifact. The selected configuration must
exist in the recommendation. An `accepted` decision preserves the selected
configuration; a `modified` decision must provide an explicit target
configuration. Only accepted or modified targets open the code-assessment and
runtime-validation decision gate. Runtime execution remains separately
authorized and must not be inferred from this gate.

### Phase 4 code assessment artifact

The deterministic `assess_code_architecture.py` helper consumes a source
repository and an accepted or modified Human decision. It emits a
`code-assessment.schema.json` artifact at L1 containing the target decision,
current static configuration, components, marker-derived classifications,
source references with optional line ranges and revision, and findings. Each
finding compares one target dimension and is classified as `implemented`,
`partially_implemented`, `missing`, `conflicting`, or `unknown`. This artifact
is static evidence only; it does not contain measured resource, capacity,
latency, cost, or runtime results.

### Phase 5 resource model artifact

The deterministic `model_resource_efficiency.py` helper consumes explicit JSON
resource observations and workload scenarios and emits a
`resource-model.schema.json` artifact at L2. Resource profiles preserve
allocation, usage, and billing layers. Scenarios preserve duration, workload
units, formulas, input references, supplied cost terms, and sensitivity
ranges. Calculated values are labeled `calculated`; missing inputs and
unresolved cost terms remain visible in `limitations`.

### Phase 6 trade-off report artifact

The deterministic `compare_architecture_tradeoffs.py` helper consumes the
recommendation catalog and an explicit baseline configuration. It emits a
`tradeoff-report.schema.json` artifact containing applicable alternatives,
explicit exclusions, dimension-level trade-offs, migration and operational
implications, validation needs, and a separate Human decision state. It does
not emit a rank, score, universal winner, or automatic acceptance.

### Phase 7 simulation artifact

The deterministic `simulate_workload.py` helper emits a `simulation.schema.json`
artifact at L3 for the declared single-queue model. The artifact preserves
model version, assumptions, source references, normalized parameters, trace,
and metrics labeled `simulated`. It is not an executed benchmark and does not
establish production capacity or runtime quality.

### Phase 8 runtime-validation plan artifact

The deterministic `plan_runtime_validation.py` helper emits a
`runtime-validation-plan.schema.json` artifact at L4. It requires an accepted
or modified Human decision with `runtime_validation_allowed=true`, a declared
environment and revision, comparable functionality/workload/service-quality
controls, explicit metrics, acceptance criteria, source references, and
reproducible instructions. Planned metrics and checks have evidence class
`unknown`; explicit execution authorization is recorded as
`authorized_not_executed` and never causes this helper to execute a target.
The artifact cannot claim measured results or a passed benchmark. A future
executor must preserve the plan and separately capture actual measurements.

### Phase 8 runtime-validation report artifact

The authorized `execute_runtime_validation.py` helper emits a
`runtime-validation-report.schema.json` artifact only after its explicit
authorization and sandbox checks pass. It records command runs, bounded output,
wall-clock duration, explicitly emitted `measured` metrics, acceptance-criteria
evaluation, failures, and separate supplied billing quantities. It uses argv
execution with no shell and never modifies an analyzed repository. A report
with `not_executed` or `blocked` status contains no measured command result.

### Phase 9 research-extension artifact

The deterministic `propose_research_extensions.py` helper emits a
`research-extension.schema.json` artifact at research maturity. It accepts
only explicitly supplied `unknown` or `conflicting` findings and preserves
their research questions, hypotheses, candidate explanations, variables,
controls, metrics, and source references. Every proposal remains `deferred`
with evidence class `unknown`; prototype execution, empirical results,
autonomous architecture decisions, and generalization are explicitly
disallowed. The helper does not infer a root cause or select an architecture.

### Research replication report artifact

The separately authorized `execute_research_protocol.py` helper emits a
`research-execution-report.schema.json` artifact for repeated sandboxed
protocol runs. It preserves replication count, controls, measured observations,
and failures while explicitly setting root-cause status to `not_established`,
architecture acceptance to false, and generalization to `not_attempted`.

## Artifact names

When applicable, use these stable names:

`architecture-drivers.md`, `architecture-drivers.json`, `questionnaire-session.md`, `architecture-inventory.md`, `architecture-inventory.json`, `architecture-classification.md`, `resource-profile.md`, `baseline-architecture.md`, `architecture-options.md`, `architecture-options.json`, `architecture-decision.md`, `alternative-architectures.md`, `workload-scenarios.md`, `resource-efficiency-analysis.md`, `architecture-tradeoff-report.md`, `code-architecture-assessment.md`, `evidence-register.md`, `runtime-validation-plan.md`, `runtime-validation-report.md`, `benchmark-plan.md`, and `analysis-summary.md`.

## Partial results

If only architecture drivers are available, return normalized drivers and the highest supportable architecture recommendation result. If only source evidence is available, return the highest supportable L1 result and any clearly labeled L2 assumptions. If both are available, continue to code assessment after a Human target decision is supplied. Do not block the run merely because source, L3, or L4 evidence is absent. Add missing evidence and validation steps to `limitations`, `runtime-validation-plan.md`, or `benchmark-plan.md`.

## Failure behavior

The Skill should fail clearly when neither architecture drivers nor a source boundary is supplied, or when the supplied context is unreadable or contradictory enough to prevent a meaningful result. It should return partial results with explicit unknowns when a specific optional artifact is missing. It must not silently continue with fabricated values.
