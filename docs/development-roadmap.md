# Development Roadmap

This roadmap is proposed, not an implementation commitment. Each phase requires review of its acceptance criteria before the next phase begins.

## Phase 0 — Specification and review

Finalize the requirements-driven purpose, versioned question-bank contract, input/output schemas, Human decision boundary, evidence rules, examples, and test plan. Resolve open questions about scope, sensitive evidence, first adapters, and output formats.

## Phase 1 — Architecture-driver foundation (completed)

The versioned plain-text questionnaire, stable question IDs, predefined
follow-up rules, and requirements-only fixture are available. A deterministic
file-based normalizer now captures provenance, preserves canonical order, and
represents missing or unclear answers as `unknown` or `needs_clarification`.
The deterministic questionnaire-session helper now captures canonical
questions from either a Markdown answer file or a controlled conversation
input, preserving original text, normalized values, source references,
ambiguity, and clarification history. The dependency-free contract validator
validates generated JSON artifacts, including local references, conditional
branches, alternatives, required properties, and stable diagnostics. This
phase's interpretation boundary is intentionally structural; provider/LLM
semantic interpretation remains outside the phase. Generated artifacts must
not claim implementation or runtime facts.

## Phase 2 — Requirements-driven recommendation (in progress)

The bounded deterministic option generator, independent Architecture
Configuration dimensions, explicit exclusions, requirement claims, trade-off
conditions, assumptions, validation gaps, and Human decision gate are available
for the initial candidate catalog. A deterministic Human decision recorder now
preserves accepted and modified targets while keeping proposed, rejected, and
deferred decisions blocked. The deterministic analysis orchestrator now
integrates recommendation, decision recording, contract validation, and the
later-stage gate without accepting a target automatically. Semantic option
discovery and broader applicability rules remain future work. The generator
must not create an automatic final architecture decision or universal ranking.

## Phase 3 — Read-only source discovery (completed)

A deterministic read-only inventory helper now records repository files,
stable IDs, content hashes, supported declared dependencies,
configuration/deployment artifacts, source references, explicit exclusions, and
limitations. It starts with fixture-driven behavior and no target-system
mutation. The inventory now recognizes a broader manifest/deployment/CI
matrix, including Node, Python, Go, Rust, JVM, .NET, Ruby, Elixir, container,
serverless, Terraform, Kubernetes, Helm, and common CI artifacts. A separate
bounded L1 static classification hook reuses marker rules without requiring a
Human target decision. This phase is optional for requirements-only
recommendation runs and required for source-based assessment. Fixture-driven
validation passed; unsupported patterns remain explicit limitations.

## Phase 4 — L1 classification and code assessment (completed)

The bounded read-only assessment helper now compares an accepted or modified
Human target with marker-derived classifications for the eight independent
architecture dimensions. It preserves source references, line ranges,
repository revision, component/deployment groups, evidence classes,
limitations, migration implications, and the five finding states. Broader
semantic parsing, provider-specific adapters, and runtime evidence remain
future work.

## Phase 5 — L2 resource modeling (completed)

The deterministic resource model now accepts explicit allocation, usage, and
billing observations, supported unit conversions, workload scenarios,
sensitivity ranges, and supplied cost terms. It preserves formulas and source
references and marks calculated outputs separately from observations. Provider
pricing, source-derived resource inference, and runtime measurement remain
outside this bounded phase.

## Phase 6 — Alternative modeling and trade-offs (completed)

The deterministic trade-off comparer now compares recommendation configurations
against an explicit baseline by independent dimension. It preserves
applicability and exclusions, benefits, costs, risks, migration and operational
implications, validation needs, and a separate Human decision state without
ranking or accepting an option automatically.

## Phase 7 — L3 simulation (in progress)

The deterministic queue simulation helper supports piecewise-constant arrival
phases, explicit service capacity, reproducible traces, model assumptions, and
simulated metrics. It does not execute a target system or claim measured
behavior. Additional simulation models remain future work. Phase 7
implementation is complete.

## Phase 8 — L4 validation planning and execution boundary

The deterministic runtime-validation plan helper now requires an accepted or
modified Human target, an explicit environment/revision, comparable
functionality/workload/service-quality controls, metrics, acceptance criteria,
and reproducible instructions. It produces planned checks with unknown
evidence status and preserves explicit authorization as `authorized_not_executed`;
it does not execute a target or claim a benchmark passed. The sandboxed
executor now requires plan authorization, execution-input authorization, and
an explicit caller flag; captures only actual command duration/process status
and explicitly emitted measurements; and preserves billing quantities
separately. It does not modify the analyzed repository or infer provider
prices.

## Phase 9 — Research extensions

The deterministic research-extension helper now turns explicitly supplied
unknown or conflicting findings into deferred proposals containing a research
question, hypothesis, candidate explanations, experiment variables, controls,
metrics, and source references. It does not infer root causes, execute
prototypes, collect empirical evidence, make autonomous architecture
decisions, or generalize results. Phase 9 contract generation is complete. A
separate authorized replication executor now captures measured observations
without changing the proposal or crossing the root-cause, architecture
acceptance, or generalization boundary.

## Phase 10 — Provider-neutral report projection (completed)

The deterministic report generator now projects a validated analysis envelope
into Markdown summaries, architecture-option and evidence views, CSV findings
and runtime criteria, and a validated report manifest. It preserves evidence
classes, Human decision state, limitations, and execution status without
introducing ranking, semantic interpretation, or provider pricing.

## Phase 11 — Research replication and product audit (completed)

The research protocol executor now repeats only an explicitly authorized argv
protocol inside a declared sandbox and records measured observations with a
fixed non-generalization boundary. The product audit checks required scripts,
Python syntax, JSON schemas, local `$ref` targets, and required documentation.
The audit does not replace the test suite or validate external providers.

## Exit conditions for the first implementation release

- P0 requirements and AC-01 through AC-16 pass.
- Questionnaire, requirements-only, combined, code-assessment, and runtime-validation fixtures pass their contract checks.
- L1 output is traceable and reproducible.
- L2 calculations are deterministic and unit-tested if included.
- Read-only, Human decision, and authorization boundaries are enforced.
- Bounded L3 simulation, L4 planning, authorized execution, and research
  replication preserve their distinct evidence classes and authorization
  boundaries.
