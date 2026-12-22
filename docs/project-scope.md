# Project Scope

## Objective

Architecture Trade-off Analysis (ATA) is a general-purpose AI Agent Skill that uses engineering evidence from an unfamiliar system to identify its architecture, characterize execution and resource behavior, model applicable alternatives, and compare their trade-offs.

The intended result is a traceable analysis package, not a generic architecture opinion. A reader must be able to distinguish what the repository shows, what the analyst inferred, what was assumed, what was calculated or simulated, what was measured, and what remains unknown.

## In scope

- Source-code, project-structure, dependency, configuration, deployment-artifact, and optional runtime-evidence discovery.
- Multi-dimensional architecture classification and architecture-configuration modeling.
- Component resource profiles and lifecycle characterization.
- Baseline and applicable alternative architecture models.
- Workload scenario definition, deterministic resource/cost calculations, and break-even analysis when inputs support them.
- Trade-off analysis across efficiency, performance, scale, cost, complexity, reliability, security, and operational concerns.
- Validation and benchmark planning with reproducible instructions and acceptance criteria.
- Markdown deliverables with stable IDs, source references, assumptions, limitations, and optional machine-readable data.

## Out of scope for initialization

- A complete parser for every programming language or deployment platform.
- Automatic production changes, migrations, deployments, or benchmark execution.
- Guaranteed discovery of runtime behavior from source code alone.
- Provider-specific pricing as a universal truth.
- A single architecture score or an unconditional recommendation.
- Autonomous architecture invention claims. Experimental architectures are hypotheses until validated.
- Selection or modification of the repository's OSS license.

## Primary users

- Architects evaluating a current system and possible evolution paths.
- Engineering teams preparing an evidence-backed architecture review.
- Platform and FinOps teams modeling resource efficiency and cost boundaries.
- Researchers studying AI-assisted architecture discovery and validation.
- Reviewers who need to audit the evidence behind an AI-generated architecture report.

## Operating boundaries

1. A source-only run may produce L1 findings and limited L2 estimates, but it must state missing runtime evidence.
2. Runtime claims require measurements or supplied runtime records; configuration values are not usage measurements.
3. Architecture alternatives are generated only when the observed system characteristics make them applicable.
4. Workload parameters require a source reference or an explicit assumption.
5. Any operation that changes the analyzed system or its environment requires separate authorization.

## Maturity model

| Level | Name                               | Minimum evidence                                                             | Result                                                           |
| ----- | ---------------------------------- | ---------------------------------------------------------------------------- | ---------------------------------------------------------------- |
| L1    | Static Architecture Analysis       | Source, structure, dependencies, and configuration                           | Architecture inventory and classification with static findings   |
| L2    | Resource Estimation and Modeling   | L1 plus resource/configuration inputs and workload assumptions               | Resource profiles, formulas, scenarios, and calculated estimates |
| L3    | Workload Simulation                | L2 plus a declared simulation model and parameters                           | Simulated behavior with model limitations                        |
| L4    | Empirical Benchmark and Validation | Comparable test environment, workload, measurements, and acceptance criteria | Measured comparison and validation results                       |

The Skill should continue at the highest supported level and explicitly list the evidence required to reach the next level.

## Success definition

The initialization is successful when the project has an approved scope, stable contracts and schemas, a reproducible evidence model, an initial Skill instruction set, an explicit test strategy, and a roadmap that keeps engine implementation separate from the specification.
