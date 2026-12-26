# Analysis Methodology

ATA has four workflow stages. Evidence maturity (`L1` to `L4`) is a separate axis from the workflow stage. A requirements-only recommendation can be complete for Stage 2 while still lacking the source evidence needed for Stage 3 or the runtime evidence needed for Stage 4.

## Stage 1 — Architecture-driver elicitation

### Phase 0 — Normalize architecture drivers

Load a versioned plain-text questionnaire or equivalent requirements file. Ask canonical questions by stable ID, use predefined follow-ups, preserve the original answer, and normalize the result into architecture-driver fields. Record units, ranges, priorities, source, ambiguity, clarification history, questionnaire version, Skill version, and unknowns.

Architecture drivers include non-functional requirements, functional boundaries, business constraints, regulatory constraints, and existing technology constraints. The LLM may explain and clarify a canonical question but must not silently replace it with an invented question. A proposed extension requires Human review before it becomes part of the core question bank.

The conversation and file-based input paths must produce the same normalized representation.

## Stage 2 — Architecture recommendation

### Phase 1 — System and source discovery when available

Inventory supplied repositories and artifacts. The deterministic Phase 3 helper
records relative files, stable IDs, supported dependency manifests,
configuration/deployment artifacts, exclusions, and source references without
executing code or modifying the supplied repository. Semantic system-boundary,
component, service-boundary, entry-point, execution-path, dependency-graph,
data-flow, control-flow, external-service, and deployment-unit interpretation
remains a later code-assessment concern. This phase is optional for a
requirements-only run and mandatory before source-based code assessment.

### Phase 2 — Resource characterization

For each relevant component, describe CPU, memory, GPU, storage, disk I/O, network I/O, database connections, external API calls, LLM/token use, process lifetime, initialization, duration, concurrency, idle allocation, and state persistence. Keep allocation, usage, and billing quantities separate. Requirements-only runs may record targets and assumptions without presenting them as observations.

The first deterministic L2 implementation accepts explicit JSON observations
and scenarios. It converts only declared compatible units, keeps allocation,
usage, and billing layers separate, and emits calculations with formulas and
input references. Missing duration, workload, or cost inputs remain unknown
or unresolved; no provider price or runtime usage is inferred.

### Phase 3 — Baseline and target context modeling

Create the supplied or observed Architecture Configuration when source evidence exists. Separately record the architecture drivers, desired quality attributes, target constraints, workload assumptions, performance targets, infrastructure dependencies, known bottlenecks, and unknown information. Do not treat a recommendation as an accepted target before the Human decision gate.

### Phase 4 — Alternative architecture modeling

Generate only alternatives that address an architecture driver or visible constraint. Consider monolithic, modular monolith, microservices, container-based deployment, serverless, hybrid, and experimental configurations where applicable. Record excluded options and reasons. Mark experimental designs as hypotheses.

### Phase 5 — Workload scenario modeling

Define relevant idle, low, normal, peak, bursty, sustained-high, concurrent, long-running, and failure/recovery scenarios. For every parameter, record a source or explicit assumption, unit, range, and whether it is configured, estimated, simulated, or measured.

The first L3 implementation is a declared deterministic single-queue model
with piecewise-constant arrivals. It publishes model version, assumptions,
normalized parameters, a trace, and metrics labeled `simulated`. It is not a
benchmark and cannot establish runtime capacity, latency, cost, or availability.

### Phase 6 — Resource efficiency analysis

Apply deterministic formulas to supported scenarios. Preserve inputs, units, formulas, conversion factors, output precision, and uncertainty. Calculate utilization, idle ratio, throughput, latency, scaling overhead, cost per workload unit, and break-even points only when the inputs justify them.

### Phase 7 — Trade-off and recommendation analysis

Compare configurations across resource efficiency, performance, scalability, cost, operational and implementation complexity, migration cost, reliability, availability, maintainability, observability, security, vendor lock-in, and failure isolation. Present dimension-level trade-offs, decision conditions, and validation gaps. Do not generate a universal weighted ranking.

The bounded Phase 2 generator may provide a fixed provider-neutral candidate
catalog from normalized drivers. Its requirement claims are inferred from
explicit answer status and deterministic markers; they are not measurements or
proof that a target will be met. Unsupported requested candidates remain
explicit exclusions, and every generated package stops at the Human decision
gate.

The first deterministic Phase 6 comparer consumes that catalog and an explicit
baseline. It emits dimension-level differences and carries forward the option's
conditions, benefits, costs, risks, migration implications, operational
implications, and validation needs. It deliberately emits no rank, score, or
automatic acceptance.

The first L4 implementation is a deterministic validation-plan generator. It
requires an accepted or modified Human target, a declared environment and
revision, comparable functionality/workload/service-quality controls, explicit
metrics, acceptance criteria, and reproducible instructions. It creates
planned checks with `unknown` evidence status. Authorization is recorded but
does not execute a target; no metric becomes `measured` and no benchmark is
reported as passed until a separately authorized executor captures evidence.

## Human decision gate

The recommendation output is a decision-support package. A Human reviewer must accept, modify, reject, or defer the target architecture before the Skill treats it as the input to code assessment or runtime validation. Preserve the selected configuration, rationale, reviewer state, assumptions, and unresolved questions as an architecture decision artifact.

## Stage 3 — Code architecture assessment

### Phase 8 — Compare the accepted target with current code

When a source repository and accepted target are available, compare the target Architecture Configuration and architecture drivers with the current code. Classify findings as implemented, partially implemented, missing, conflicting, or unknown from available source evidence. Preserve file paths, symbols, line ranges when available, repository revision, evidence class, assumptions, limitations, migration implications, and suggested validation.

This phase is static or source-based unless separate runtime evidence is supplied. It must not claim measured latency, utilization, cost, capacity, or failure frequency from source structure alone.

The first deterministic implementation uses bounded path and content markers
over source, configuration, deployment, CI, and dependency-manifest files. A
marker-derived value is an `inferred` classification with an `observed` source
reference. A missing marker is a gap in static evidence, not proof that a
runtime capability is absent. Unsupported or unreadable evidence remains
`unknown`. The assessment is unlocked only by an accepted or modified Human
decision and does not change the inspected repository.

## Stage 4 — Runtime validation

### Phase 9 — Validation and benchmark planning

For claims not established by requirements, static analysis, or deterministic modeling, specify validation requirements, benchmark scenarios, metrics, environment, expected results, acceptance criteria, authorization, and reproducible execution instructions. Comparable functionality, workload, and service-quality constraints are mandatory.

### Phase 10 — Authorized execution and report generation

Execute checks only when explicitly authorized in an appropriate environment
through a future executor. Capture actual measurements, billing quantities,
test revision, workload parameters, and failures. Generate the applicable
Markdown artifacts and optional JSON/CSV data. Include the analysis stage,
maturity level, decision conditions, evidence register, assumptions,
limitations, validation status, and next steps.

## Responsibility boundaries

| Responsibility                                 | AI-assisted analysis                                 | Deterministic tooling                              | Human reviewer                                     |
| ---------------------------------------------- | ---------------------------------------------------- | -------------------------------------------------- | -------------------------------------------------- |
| Canonical question explanation                 | Explain and clarify without changing the question ID | Validate question structure and branching          | Confirm important meanings and constraints         |
| Requirement normalization                      | Map answers to structured fields and flag ambiguity  | Validate types, units, ranges, and required fields | Confirm priorities, targets, and acceptable ranges |
| Semantic discovery and architecture hypothesis | Primary                                              | Support                                            | Confirm important boundaries                       |
| Formula calculation and unit conversion        | Explain inputs and formulas                          | Primary                                            | Review assumptions                                 |
| Schema and consistency validation              | Interpret errors                                     | Primary                                            | Resolve policy questions                           |
| Architecture recommendation                    | Generate options and trade-offs                      | Check applicability and output consistency         | Accept, modify, reject, or defer the target        |
| Code assessment                                | Trace source evidence and identify gaps              | Validate references and schema shape               | Confirm scope and approve migration priorities     |
| Workload/business constraints                  | Elicit and document                                  | Validate shape                                     | Supply or approve                                  |
| Runtime validation                             | Plan or execute only authorized checks               | Execute reproducibly and capture measurements      | Authorize environment access and assess results    |
| Final architecture decision                    | Provide evidence and conditions                      | Provide evidence                                   | Own the decision                                   |

## Analysis limits

Requirements-only analysis can propose and compare architecture options, but cannot establish implementation conformity or runtime behavior. Source-only analysis can identify structure and likely resource drivers, but cannot establish runtime utilization, tail latency, actual cost, failure frequency, or service capacity without runtime evidence. The report must state these limits rather than fill them with generic defaults.

## Research extensions

Research extensions begin only from explicit unresolved `unknown` or
`conflicting` findings. The bounded helper records supplied research questions,
hypotheses, candidate explanations, experiment variables, controls, metrics,
and source references as deferred proposals. It does not infer root causes,
execute prototypes, collect empirical results, accept an architecture, or
generalize beyond the declared component, revision, environment, and
workload. Each future experiment requires separate Human scope, authorization,
and evidence capture.
