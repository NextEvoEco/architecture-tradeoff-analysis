# Requirements

## Functional requirements

### Discovery and classification

- **FR-01** The Skill shall accept a source repository, project directory structure, dependency definitions, and available configuration files as the required analysis input.
- **FR-02** The Skill shall accept optional architecture documents, deployment artifacts, CI/CD configuration, database schemas, logs, metrics, benchmark results, pricing, workload profiles, forecasts, and SLA/SLO requirements.
- **FR-03** The Skill shall identify system boundaries, components, service boundaries, entry points, execution paths, dependencies, data/control flows, external services, and deployment units when evidence permits.
- **FR-04** The Skill shall classify the current system using the independent dimensions defined in `architecture-classification.md`.
- **FR-05** The Skill shall represent the baseline and each alternative as an Architecture Configuration with dimension values and evidence references.

### Modeling and comparison

- **FR-06** The Skill shall characterize component resources, lifecycle, concurrency, state, initialization, and external calls without conflating configured, observed, measured, or billable values.
- **FR-07** The Skill shall model applicable alternatives, including a documented exclusion reason for an inapplicable requested style.
- **FR-08** The Skill shall support idle, low, normal, peak, bursty, sustained-high, concurrent, long-running, and failure/recovery workload scenarios when the evidence or assumptions support them.
- **FR-09** The Skill shall preserve formulas, units, input parameters, assumptions, and source references for resource-efficiency calculations.
- **FR-10** The Skill shall compare baseline and alternatives across the defined trade-off dimensions without collapsing them into an unsupported single score.
- **FR-11** The Skill shall identify benefits, costs, engineering effort, migration implications, risks, and validation needs for each material trade-off.

### Evidence and outputs

- **FR-12** The Skill shall classify material claims as `observed`, `inferred`, `assumed`, `calculated`, `simulated`, `measured`, or `unknown`.
- **FR-13** Each material finding shall include a stable ID, component/configuration, evidence class, source reference, method, assumptions, result, confidence justification, limitations, and required validation.
- **FR-14** The Skill shall label the highest completed maturity level and distinguish planned validation from completed validation.
- **FR-15** The Skill shall produce the deliverables listed in the input/output contract when their scope is applicable.
- **FR-16** The Skill shall provide JSON or CSV alongside Markdown when a result is intended for deterministic reuse, aggregation, or later validation.

### Safety and authorization

- **FR-17** The Skill shall operate read-only by default.
- **FR-18** The Skill shall not modify target source code, deployment configuration, infrastructure, or runtime state without explicit authorization.
- **FR-19** The Skill shall not claim a benchmark, measurement, or validation result that was not actually executed or supplied as evidence.

## Non-functional requirements

- **NFR-01 Traceability:** Every material conclusion must point to resolvable source evidence or a clearly marked assumption/unknown.
- **NFR-02 Reproducibility:** Calculations and transformations must be deterministic for the same inputs, tool version, parameters, and revision.
- **NFR-03 Portability:** The specification must not require one programming language, framework, cloud provider, LLM, or agent platform.
- **NFR-04 Explainability:** Reports must expose assumptions, limitations, confidence, alternatives, and validation gaps.
- **NFR-05 Conservatism:** Missing evidence must reduce claim strength; it must never be silently replaced by a precise fabricated value.
- **NFR-06 Extensibility:** New architecture dimensions, evidence sources, metrics, and output formats must be addable without changing existing meanings.
- **NFR-07 Context efficiency:** The Skill entry point must remain concise and defer detailed methods, schemas, and templates to references.
- **NFR-08 Auditability:** Stable IDs, source references, repository revision, schema versions, and run metadata must be retained where available.
- **NFR-09 Comparability:** Baseline and alternatives must use comparable functionality, workload, service-quality constraints, and declared environment assumptions.
- **NFR-10 Security:** Secrets, credentials, private prompts, and unnecessary sensitive source content must not be copied into reports.

## Priority

P0 requirements define the read-only evidence contract, classification model, finding traceability, and report limitations. P1 requirements define deterministic resource modeling and reusable machine-readable output. P2 requirements cover simulation, benchmark execution, and research extensions.
