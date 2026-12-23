# Requirements

## Functional requirements

### Discovery and classification

- **FR-01** The Skill shall accept architecture drivers, a source repository/source bundle, or both as the analysis context. At least one must be supplied.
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

### Requirements-driven workflow

- **FR-20** The Skill shall support a versioned, plain-text architecture-driver questionnaire with stable question IDs, answer formats, predefined follow-up rules, output fields, and questionnaire versions.
- **FR-21** The Skill shall accept interactive conversation answers and file-based answers and normalize both paths into the same architecture-driver representation.
- **FR-22** The Skill shall preserve the canonical question ID, original answer, normalized value when available, answer source, ambiguity, clarification history, and questionnaire/Skill versions for every answer.
- **FR-23** The Skill shall not silently replace a canonical question with an invented question. A new question proposed during analysis shall remain an extension proposal until Human review accepts it.
- **FR-24** The Skill shall generate architecture options from normalized architecture drivers and shall state the requirements satisfied, unsatisfied, assumptions, exclusions, trade-offs, and validation needs for each material option.
- **FR-25** The Skill shall keep an architecture recommendation separate from an accepted architecture decision. A Human decision state shall record acceptance, modification, rejection, or deferral before code assessment or runtime validation uses the target architecture.
- **FR-26** The Skill shall compare an accepted target architecture with the current codebase when both are supplied and classify findings as implemented, partially implemented, missing, conflicting, or unknown.
- **FR-27** The Skill shall treat runtime validation as a separate authorized stage and shall preserve authorization, environment, revision, workload, measurements, billing quantities, and acceptance results.
- **FR-28** The Skill shall produce a partial requirements-only result without requiring a source repository and shall state which code and runtime conclusions remain unknown.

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
- **NFR-11 Question stability:** The same questionnaire version and answer context shall preserve stable canonical question IDs and output fields across supported runs.
- **NFR-12 Decision separation:** AI recommendations, Human decisions, code assessments, and runtime validation results shall remain distinguishable in artifacts and output envelopes.

## Priority

P0 requirements define the read-only evidence contract, architecture-driver intake, Human decision boundary, classification model, finding traceability, and report limitations. P1 requirements define deterministic resource modeling, normalized question/answer reuse, and machine-readable output. P2 requirements cover simulation, benchmark execution, and research extensions.
