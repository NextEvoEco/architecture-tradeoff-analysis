# Test Strategy

The test suite will be fixture-driven and will not require mutation of a target repository. Each fixture should have its applicable questionnaire/answer file or source/configuration bundle, an input manifest, expected architecture-driver or classification assertions, and expected evidence/limitation assertions.

## Required positive fixtures

1. Requirements-only architecture-driver answer file.
2. Combined requirements and source repository.
3. Persistent monolithic application.
4. Modular monolithic application.
5. Microservices application.
6. Containerized application.
7. Event-driven serverless application.
8. Hybrid application.
9. Long-running worker.
10. LLM-based application.

Requirements-only fixtures must verify that architecture options can be generated without a source repository and that code/runtime conclusions remain explicitly unknown. Combined fixtures must verify that code assessment is blocked until a Human target decision is supplied.

Fixtures must verify that multiple architecture dimensions compose correctly. For example, a modular monolith can be containerized, and a microservice can be persistent or on-demand.

## Required assertions

- classification correctness and ambiguity handling;
- canonical question IDs, questionnaire versions, and predefined follow-up selection;
- conversation/file answer normalization into the same architecture-driver representation;
- requirements-only, source-only, and combined input-mode handling;
- Human decision gating before code assessment and runtime validation;
- source-reference traceability;
- resource formula and unit-conversion correctness;
- configured/observed/measured/billing separation;
- missing-information and unknown handling;
- assumption transparency;
- alternative applicability and exclusion reasons;
- report/schema consistency;
- reproducibility for deterministic calculations;
- absence of architecture bias and universal rankings.

## Negative cases

- Source code contains no runtime metric, but output claims measured utilization.
- Requirements-only input contains no source repository, but output claims current-code conformity.
- Architecture recommendation is used as an accepted target without a Human decision state.
- A generated follow-up question is not present in the versioned question bank and is not marked as a proposed extension.
- Configuration declares a capacity, but output calls it actual usage.
- A benchmark is planned but output says it passed.
- A requested alternative is inapplicable, but output gives it an unqualified score.
- Required source reference or finding field is missing.
- Workload parameter has neither a source nor an explicit assumption.
- Calculator receives incompatible units or missing required inputs.
- Output includes secrets or unnecessary sensitive source content.

The Phase 1 deterministic questionnaire normalizer is covered by
`test_questionnaire_normalization.py`. It verifies stable canonical ordering,
choice extraction, source references, explicit unknown handling, rejection of
unknown question IDs, and questionnaire-version mismatch handling. The broader
acceptance matrix remains the plan for later implementation phases.

The Phase 2 deterministic option generator is covered by
`test_architecture_recommendation.py`. It verifies independent dimension
composition, inferred-versus-unknown evidence classes, explicit exclusions,
deterministic output, no ranking, and the Human decision gate that blocks code
assessment and runtime validation.

The Phase 2 Human decision recorder is covered by
`test_architecture_decision.py`. It verifies candidate traceability, accepted
and modified target preservation, blocked proposed/rejected/deferred states,
and rejection of unknown or incomplete targets.

The Phase 3 read-only source discovery helper is covered by
`test_source_discovery.py`. It verifies deterministic inventory output, stable
file IDs, declared dependency and configuration discovery, explicit sensitive
path exclusion, scope exclusion, and unknown revision handling without
modifying the fixture repository.

The Phase 4 read-only code assessment helper is covered by
`test_code_assessment.py`. It verifies Human decision gating, deterministic
eight-dimension classification, implemented/partial/missing/conflicting
finding states, source-reference and line-range traceability, revision
preservation, unknown revision handling, and the absence of measured or
simulated claims.

The Phase 5 deterministic resource model is covered by
`test_resource_model.py`. It verifies reproducibility, allocation/usage/billing
separation, compatible unit conversion, explicit formulas, utilization and
cost composition, sensitivity ranges, missing-input limitations, and invalid
unit rejection without inventing values.

The Phase 6 deterministic trade-off comparer is covered by
`test_tradeoff_comparison.py`. It verifies reproducibility, independent
dimension comparison, explicit exclusions, unknown baseline handling,
traceable references, Human decision separation, and the absence of ranking or
scoring fields.

The Phase 7 declared simulation helper is covered by `test_simulation.py`. It
verifies reproducibility, model and assumption publication, burst backlog
behavior, simulated-only evidence labels, phase coverage validation, and
partial status for unknown inputs.

The Phase 8 runtime-validation plan helper is covered by
`test_runtime_validation_plan.py`. It verifies deterministic planned checks,
the accepted/modified Human decision gate, all three comparability controls,
explicit authorization without execution, unknown evidence status, and
rejection of undeclared metric references.

The Phase 9 research-extension helper is covered by
`test_research_extensions.py`. It verifies deterministic deferred proposals,
preservation of unknown/conflicting findings, explicit non-execution and
non-generalization boundaries, rejection of resolved findings, and required
hypothesis inputs.
