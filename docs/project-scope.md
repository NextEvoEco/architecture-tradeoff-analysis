# Project Scope

## Objective

Architecture Trade-off Analysis (ATA) is a general-purpose AI Agent Skill that uses explicit architecture drivers, current code evidence, and authorized runtime evidence to optimize architecture solution choices. It captures requirements, models applicable alternatives, records a Human decision, assesses the accepted target against current code, and validates selected claims when evidence and authorization permit.

The intended result is a traceable decision-support package, not a generic architecture opinion or an automatic final decision. A reader must be able to distinguish what the requirements report, what the repository shows, what the analyst inferred, what was assumed, what was calculated or simulated, what was measured, and what remains unknown.

## In scope

- Source-code, project-structure, dependency, configuration, deployment-artifact, and optional runtime-evidence discovery.
- Versioned plain-text architecture-driver questionnaires and requirements-file intake.
- Interactive or file-based answer normalization with stable question IDs and provenance.
- Multi-dimensional architecture classification and architecture-configuration modeling.
- Requirements-driven architecture option generation and trade-off analysis.
- Explicit Human acceptance, modification, rejection, or deferral of an architecture recommendation.
- Comparison of an accepted target architecture with a current source repository.
- Component resource profiles and lifecycle characterization.
- Baseline and applicable alternative architecture models.
- Workload scenario definition, deterministic resource/cost calculations, and break-even analysis when inputs support them.
- Trade-off analysis across efficiency, performance, scale, cost, complexity, reliability, security, and operational concerns.
- Validation and benchmark planning with reproducible instructions and acceptance criteria.
- Markdown deliverables with stable IDs, source references, assumptions, limitations, and optional machine-readable data.

## Out of scope for initialization

- A complete parser for every programming language or deployment platform.
- A requirement-free architecture recommendation based only on generic best practices.
- Automatic production changes, migrations, deployments, or benchmark execution.
- Guaranteed discovery of runtime behavior from source code alone.
- Provider-specific pricing as a universal truth.
- A single architecture score or an unconditional recommendation.
- Autonomous architecture invention claims. Experimental architectures are hypotheses until validated.
- Selection or modification of the repository's OSS license.

## Primary users

- Architects evaluating a current system and possible evolution paths.
- Architects evaluating a new solution from requirements before implementation.
- Engineering teams preparing an evidence-backed architecture review.
- Platform and FinOps teams modeling resource efficiency and cost boundaries.
- Researchers studying AI-assisted architecture discovery and validation.
- Reviewers who need to audit the evidence behind an AI-generated architecture report.

## Operating boundaries

1. A run may be requirements-only, source-only, or combined. At least one of architecture drivers or a source boundary is required.
2. A requirements-only run may produce normalized drivers and architecture options, but it must label unconfirmed implementation and runtime behavior as unknown or proposed.
3. A source-only run may produce static code findings and limited L2 estimates, but it must state missing requirements and runtime evidence.
4. Runtime claims require measurements or supplied runtime records; configuration values are not usage measurements.
5. Architecture alternatives are generated only when the architecture drivers or observed system characteristics make them applicable.
6. A recommendation is not an accepted target architecture until a Human decision state records acceptance, modification, rejection, or deferral.
7. Workload parameters require a source reference or an explicit assumption.
8. Any operation that changes the analyzed system or its environment requires separate authorization.

## Maturity model

| Level | Name                                          | Minimum evidence                                                               | Result                                                                   |
| ----- | --------------------------------------------- | ------------------------------------------------------------------------------ | ------------------------------------------------------------------------ |
| L1    | Requirements and Static Architecture Analysis | Architecture drivers and/or source, structure, dependencies, and configuration | Normalized drivers, architecture options, inventory, and static findings |
| L2    | Resource Estimation and Modeling              | L1 plus resource/configuration inputs and workload assumptions                 | Resource profiles, formulas, scenarios, and calculated estimates         |
| L3    | Workload Simulation                           | L2 plus a declared simulation model and parameters                             | Simulated behavior with model limitations                                |
| L4    | Empirical Benchmark and Validation            | Comparable test environment, workload, measurements, and acceptance criteria   | Measured comparison and validation results                               |

The Skill should continue at the highest supported level and explicitly list the evidence required to reach the next level.

Workflow stages and evidence maturity are independent. A requirements-only recommendation may be complete for the recommendation stage while still lacking the source or runtime evidence needed for code assessment or L4 validation.

## Success definition

The initialization is successful when the project has an approved scope, stable contracts and schemas, a reproducible evidence model, an initial Skill instruction set, an explicit test strategy, and a roadmap that keeps engine implementation separate from the specification.
