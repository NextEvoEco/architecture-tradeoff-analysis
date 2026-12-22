# AI-Assisted Architecture Trade-off Analysis (ATA)

`architecture-tradeoff-analysis` is an open-source AI Agent Skill specification for analyzing an unfamiliar system from engineering evidence and comparing architecture configurations. The project is language-, framework-, cloud-provider-, and model-agnostic.

## Current status

This repository is at the Project Initialization and Specification Definition stage. It contains the scope, requirements, classification model, resource model, evidence model, output contract, acceptance criteria, roadmap, schemas, examples, and an initial read-only `analyze-architecture-tradeoffs` Skill contract.

The analysis engine, benchmark runner, provider adapters, and automated report generator are intentionally not implemented yet. Implementation starts only after human review and approval of this specification.

## What the Skill is for

ATA discovers a system's architecture, execution characteristics, and resource-use patterns from source code, project structure, dependencies, configuration, deployment artifacts, and optional runtime evidence. It then models a baseline, proposes applicable alternatives, compares their engineering trade-offs, and states what must be validated empirically.

It does not produce architecture advice from generic best-practice claims alone. Every material conclusion must be traceable to observed evidence, an explicit inference, a documented assumption, a deterministic calculation, a simulation, a measurement, or an unresolved unknown.

## Similar Skills and Positioning

The following landscape comparison was prepared from public repository descriptions and the local Skill catalog on 2026-12-22. It is an orientation for users, not a claim that the listed projects are interchangeable or fully equivalent.

| Project                                                                                                                  | Main capability                                                                                                              | Overlap with ATA                                                                                  | Current distinction from ATA                                                                                                                  |
| ------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| [`architecture-skills`](https://github.com/ythalorossy/architecture-skills)                                              | C4 diagrams and repository architecture review with deterministic evidence collection and citation checks                    | Source-driven architecture inventory, diagrams, review findings, and traceable file/line evidence | Does not define ATA's multi-dimensional Architecture Configuration, resource/cost model, workload scenarios, or L1-L4 maturity model          |
| [`software-architecture-skills`](https://github.com/anilamar/software-architecture-skills)                               | A broad collection of architecture skills covering ADRs, decomposition, migrations, events, service mesh, and other patterns | Architecture patterns, migration reasoning, and decision support                                  | A collection of focused skills rather than one evidence-driven resource-efficiency and trade-off workflow                                     |
| [`GABBE arch-review`](https://github.com/andreibesleaga/GABBE/blob/main/agents/skills/architecture/arch-review.skill.md) | ATAM-oriented review using quality-attribute scenarios, sensitivity points, trade-off points, and risks                      | Explicit architecture trade-off analysis and quality-attribute reasoning                          | Does not define ATA's deterministic CPU/memory/GPU/cost calculations or evidence-classified output contract                                   |
| [`architect-review`](https://github.com/kimsanbaev-karim/architect-review)                                               | Parallel multi-agent codebase review across 22 criteria with scored summaries                                                | Architecture, complexity, scalability, memory, and execution-efficiency review                    | Uses general review scores; it is not a source-to-calculation-to-validation resource model and does not use ATA's evidence classes            |
| [`zuvo:architecture`](https://github.com/greglas75/zuvo/blob/main/skills/architecture/SKILL.md)                          | Codebase architecture review, ADR creation, system design, dependency mapping, and structural metrics                        | Repository discovery, architecture review, and decision documentation                             | Uses a CodeSift-oriented tool ecosystem and combines several architecture modes rather than specializing in cloud-neutral resource trade-offs |
| [`ADR Development Skill`](https://github.com/7architect/adr-development-skill)                                           | Approval-gated ADR workflow connecting decisions, implementation, and verification evidence                                  | Decision governance, approval boundaries, acceptance criteria, and evidence history               | Governs architecture decisions but does not itself model system resources, workload scenarios, or alternative architecture efficiency         |
| [`architecture-decisions`](https://github.com/pavi2410/agent-skills/blob/main/skills/architecture-decisions/SKILL.md)    | Create, evolve, discover, and supersede Architecture Decision Records                                                        | Decision traceability and lifecycle management                                                    | Focuses on ADR records rather than architecture discovery, resource estimation, cost modeling, or benchmark planning                          |

### Positioning summary

No exact one-to-one equivalent was identified in this initial survey. ATA combines several concerns that are usually separated across different tools:

- source-driven system discovery and architecture inventory;
- multi-dimensional Architecture Configuration rather than one architecture label;
- deterministic resource, utilization, cost, and break-even modeling;
- explicit `observed`, `inferred`, `assumed`, `calculated`, `simulated`, `measured`, and `unknown` evidence classes;
- L1 static analysis through L4 empirical validation maturity levels;
- applicable alternative architectures, exclusion reasons, and reproducible validation planning.

These projects are potential references or complementary tools, not dependencies of ATA. Their descriptions do not by themselves establish feature equivalence; users should inspect the current repository and run its checks before adopting any external Skill.

## Repository guide

- [Project scope](docs/project-scope.md) — objective, boundaries, users, and non-goals.
- [Requirements](docs/requirements.md) — functional and non-functional requirements.
- [Architecture classification](docs/architecture-classification.md) — independent dimensions and configuration rules.
- [Analysis methodology](docs/analysis-methodology.md) — nine-phase workflow and responsibility boundaries.
- [Resource efficiency model](docs/resource-efficiency-model.md) — units, formulas, scenarios, and cost rules.
- [Evidence model](docs/evidence-model.md) — evidence classes, findings, traceability, and confidence.
- [Input/output contract](docs/input-output-contract.md) — supported input and output shapes.
- [Acceptance criteria](docs/acceptance-criteria.md) — definition of ready for implementation and release.
- [Development roadmap](docs/development-roadmap.md) — proposed implementation phases.
- [Initial Skill contract](skills/analyze-architecture-tradeoffs/SKILL.md) — runtime instructions and progressive-disclosure references.

## Design principles

- Read-only by default; do not modify the analyzed system or its environment without explicit authorization.
- Compare architecture configurations, not isolated labels such as “microservices” or “serverless”.
- Keep configured, observed, measured, calculated, simulated, and unknown values distinct.
- Prefer deterministic scripts for formulas, transformation, schema validation, and reproducibility.
- Never force an inapplicable alternative or rank architectures with an unsupported single score.
- Preserve source references, assumptions, limitations, and validation requirements for every material finding.

## Expected analysis artifacts

Depending on scope and maturity, a run may produce `architecture-inventory.md`, `architecture-classification.md`, `resource-profile.md`, `baseline-architecture.md`, `alternative-architectures.md`, `workload-scenarios.md`, `resource-efficiency-analysis.md`, `architecture-tradeoff-report.md`, `evidence-register.md`, `benchmark-plan.md`, and `analysis-summary.md`. Machine-readable JSON or CSV may accompany artifacts when later reuse or deterministic calculation requires it.

## Review gate

The current deliverable stops before implementation. Reviewers should approve or correct the scope, contracts, assumptions, risks, and roadmap before the project adds an analysis engine or executes benchmarks.

The pre-existing `LICENSE` file is preserved. This initialization does not select, change, or extend an OSS license.
