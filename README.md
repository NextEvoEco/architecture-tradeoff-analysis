# AI-Assisted Architecture Trade-off Analysis (ATA)

`architecture-tradeoff-analysis` is an open-source AI Agent Skill specification for optimizing architecture choices from explicit architecture drivers. It helps a team move from non-functional requirements and constraints to comparable architecture proposals, human decisions, code-level assessment, and runtime validation.

ATA is language-, framework-, cloud-provider-, and AI-model-agnostic.

## Purpose

ATA is intended to improve architecture solution analysis, not to provide a standalone inventory of the current production environment.

The primary question is:

> Given the required qualities, constraints, and current code context, which architecture options are applicable, what trade-offs do they make, and what evidence is needed before accepting one?

Runtime and deployment evidence can strengthen the analysis, but it is a later validation layer rather than the only starting point.

## Five-stage workflow

```mermaid
flowchart LR
    A["1. Architecture drivers\nNFR questionnaire or requirements file"]
    B["2. Architecture recommendation\nOptions and trade-offs"]
    C["Human decision\nAccept, change, or reject"]
    D["3. Read-only source discovery\nInventory files, dependencies, and configuration"]
    E["4. Code architecture assessment\nCompare accepted target with current code"]
    G["5. Runtime validation\nTest the authorized target environment"]
    F["Evidence-backed decision package"]

    A --> B --> C --> D --> E --> G --> F
```

### 1. Capture architecture drivers

The Skill asks a versioned, reusable set of questions about qualities and constraints such as:

- elasticity and burst handling;
- latency, throughput, and concurrency;
- availability, recovery, and data loss tolerance;
- integration protocols, contracts, and failure handling;
- data consistency, state ownership, and retention;
- security, privacy, compliance, and data residency;
- maintainability, deployability, observability, and team constraints;
- cost boundaries and sustainability goals.

Questions are stored as plain-text artifacts, preferably Markdown, with stable IDs, answer formats, follow-up rules, output fields, and versions. Users may answer interactively with an AI assistant or fill in an answer file. Both paths produce the same normalized requirements record.

The term `architecture drivers` includes non-functional requirements, functional boundaries, business constraints, regulatory constraints, and existing technology constraints. Not every architecture driver is strictly non-functional.

### 2. Generate architecture recommendations

The AI uses the normalized drivers to produce multiple applicable architecture configurations. A recommendation includes:

- the conditions it satisfies;
- the conditions it does not satisfy;
- benefits, costs, risks, and migration implications;
- assumptions and unresolved questions;
- evidence required to validate important claims.

ATA compares independent dimensions. For example, a modular monolith may run in containers, use asynchronous messaging, and externalize state. `Serverless` is not treated as a mutually exclusive replacement for every other architecture dimension.

The AI presents decision conditions and trade-offs. It does not claim a universal best architecture or make the final decision for the Human reviewer.

### 3. Discover source evidence read-only

When a source repository is supplied, the Skill can create a deterministic
inventory of repository files, supported dependency manifests, configuration
artifacts, excluded sensitive paths, and source references. This step records
what is present without executing code, inferring architecture classification,
or changing the analyzed repository.

### 4. Assess the current code against the accepted decision

After a Human accepts or changes a recommendation, the Skill compares the accepted target architecture with the current codebase. The result classifies findings as:

- implemented;
- partially implemented;
- missing;
- conflicting;
- not determinable from available source evidence.

This is a static code architecture assessment. It may identify boundaries, dependencies, missing contracts, and migration work, but it must not claim measured latency, utilization, cost, or capacity without runtime evidence.

### 5. Validate the authorized runtime environment

The final layer tests selected claims in an authorized environment. Possible checks include load, burst, scale-out time, latency, throughput, failure recovery, resource usage, and cost-model validation.

Configuration, observation, calculation, simulation, measurement, and billing quantities remain separate. Production changes, deployment actions, and benchmark execution require explicit authorization.

## Current status

This repository contains the Project Initialization and Specification Definition
artifacts plus bounded Phase 1 through Phase 11 implementation helpers. It includes
the initial scope, requirements, architecture classification, resource model,
evidence model, input/output contract, acceptance criteria, roadmap, schemas,
examples, and the read-only `analyze-architecture-tradeoffs` Skill contract.

This revision includes a deterministic file-based questionnaire normalizer, a
canonical questionnaire-session capture helper with controlled choice-or-text
interpretation, a dependency-free JSON contract validator, an explicitly
authorized sandbox runtime executor with measurement capture, a bounded
requirements-driven architecture-option generator, a Human decision
recorder, a read-only source inventory helper, a bounded marker-based L1 code
assessment helper, a read-only static architecture classification hook, a
deterministic L2 resource model, a dimension-level
trade-off comparer, a declared deterministic L3 simulation helper, and a
deterministic L4 runtime-validation plan helper. Provider/LLM semantic
interpretation beyond the controlled boundary, provider adapters, provider
pricing adapters, and provider/LLM semantic interpretation are not implemented
yet. Provider-neutral reporting, authorized runtime execution, and authorized
research replication are available.

The deterministic `run_architecture_analysis.py` orchestrator is executable for
requirements-only and fixture-backed combined analysis. It remains bounded:
Human decisions are never created automatically, static evidence is not runtime
evidence, and no architecture benchmark is claimed to have passed.

## Related products and projects

The following initial landscape review uses public product and repository descriptions. It is a positioning reference, not a claim of feature equivalence or hands-on validation.

| Product or project                                                                                                  | Main capability                                                                                                                     | Overlap with ATA                                                     | Current distinction                                                                                                                                           |
| ------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [Catio](https://docs.catio.tech/docs/getting-started)                                                               | Architecture IDE with architecture visibility, AI optimization recommendations, ROI analysis, and business-context support          | Architecture questions, recommendations, and optimization            | Product-oriented and connected to live architecture context; ATA defines a provider-neutral, evidence-classified specification and staged validation contract |
| [Architecto](https://architecto.dev/en/docs/features)                                                               | Natural-language multi-cloud architecture options, cost modeling, code/IaC analysis, topology comparison, and optimization features | Architecture generation, cost/scalability analysis, and code context | Broader design workspace; ATA focuses on traceable architecture-driver answers, decision gates, evidence classes, and validation boundaries                   |
| [Architecture Advisor](https://github.com/programmerShinobi/architecture-advisor)                                   | Quality-attribute-driven architecture selection using project factors, constraints, NFR priorities, scores, and explanations        | Requirements-first architecture recommendation                       | Uses a fixed scoring model and ranking; ATA is designed to expose conditions and trade-offs without an unsupported universal score                            |
| [RADAR](https://ucl-badass.github.io/radar/)                                                                        | Multi-objective decision analysis under uncertainty for requirements engineering and software architecture                          | Requirements, uncertainty, and architecture decision analysis        | Research-oriented decision modelling tool; does not define ATA's complete questionnaire-to-code-to-runtime workflow                                           |
| [Voyager](https://github.com/jasonmash/voyager)                                                                     | Visual exploration of architectural configurations and quality-attribute trade-offs, including Pareto analysis                      | Multi-dimensional architecture trade-off exploration                 | Requires architecture configurations and quality data from an external source; it is not an evidence-driven discovery and validation Skill                    |
| [AWS Well-Architected Tool](https://aws.amazon.com/well-architected-tool/)                                          | Cloud workload reviews, best-practice guidance, custom lenses, milestones, and improvement tracking                                 | Quality attributes, architecture review, and improvement planning    | AWS-oriented framework and tooling rather than a cloud-neutral architecture-option analysis workflow                                                          |
| [Azure Architecture Center](https://learn.microsoft.com/en-us/azure/architecture/guide/)                            | Architecture styles, patterns, workload guidance, and Well-Architected trade-offs                                                   | Architecture design guidance and quality-attribute reasoning         | Guidance and reference architectures rather than an independent, evidence-classified alternative generator                                                    |
| [Google Cloud Well-Architected Framework](https://docs.cloud.google.com/architecture/framework)                     | Pillars, cross-pillar perspectives, assessment questions, validation checklists, and agent skills                                   | Requirements questions, quality attributes, and validation guidance  | Google Cloud framework and agent skills rather than a provider-neutral architecture decision contract                                                         |
| [SAP LeanIX Application Portfolio Assessment](https://www.leanix.net/en/use-cases/application-portfolio-assessment) | Application inventory, dependency visibility, lifecycle and fit assessments, and modernization portfolio decisions                  | Optimization and transformation decision support                     | Enterprise portfolio and application-landscape focus rather than component-level architecture solution optimization                                           |

### Positioning

The market has related capabilities, but the public descriptions reviewed for this initialization do not show one single solution that combines all of the following:

- a stable, versioned architecture-driver questionnaire;
- interactive or file-based requirements capture;
- multiple provider-neutral architecture configurations;
- explicit Human acceptance before code assessment;
- comparison of an accepted target architecture with current code;
- deterministic resource and cost modelling;
- evidence classes, source references, assumptions, and limitations;
- authorized runtime validation with reproducible test plans.

ATA should therefore differentiate through the complete evidence chain rather than through generic AI architecture diagrams or a single recommendation score.

## Installation

The current revision provides a bounded, executable provider-neutral analyzer
for deterministic requirements, static source assessment, declared modeling,
and validation planning. It is not a general semantic LLM analyzer or runtime
benchmark service.

### Clone for review

```powershell
git clone https://github.com/NextEvoEco/architecture-tradeoff-analysis.git
cd architecture-tradeoff-analysis
```

Review the Skill contract at `skills/analyze-architecture-tradeoffs/SKILL.md` and the expected adjustment plan at `FEATURE.md`.

### Register with a compatible Skill host

For an agent host that supports repository-based Skills, register or copy the following directory according to that host's installation mechanism:

```text
skills/analyze-architecture-tradeoffs/
```

The current contract is read-only by default. The executable pipeline writes
only its declared output artifacts and stops at planning when a Human decision
or explicit runtime authorization is absent.

## Usage

The recommended usage is the deterministic pipeline:

```powershell
python skills/analyze-architecture-tradeoffs/scripts/run_architecture_analysis.py `
  --input examples/minimal-requirements-only/input-manifest.json `
  --output analysis-output.json
```

For lower-level review or custom stage composition, the intended helper flow is:

1. Start with the versioned architecture-driver questionnaire or a compatible requirements file.
2. Provide an answer file and run the deterministic normalizer:

   ```powershell
   python skills/analyze-architecture-tradeoffs/scripts/normalize_architecture_drivers.py `
     --questionnaire questionnaires/nfr-core-v1.md `
     --answers examples/minimal-requirements-only/answers.md `
     --output architecture-drivers.json
   ```

3. Review unknowns and clarification items before using the normalized drivers.
4. Generate bounded architecture options and trade-offs:

   ```powershell
   python skills/analyze-architecture-tradeoffs/scripts/recommend_architecture_options.py `
     --drivers architecture-drivers.json `
     --requested modular_monolith containerized_services event_driven_serverless hybrid `
     --output architecture-options.json
   ```

5. Review conditions and unknowns; the helper does not rank options or accept a Human decision.
6. Have a Human accept, revise, or reject the proposed target architecture.
7. Provide the current repository and revision for code architecture assessment.
8. Review implemented, partial, missing, conflicting, and unknown findings.
9. Authorize a validation plan or selected tests in an appropriate environment.
10. Review the final evidence-backed decision package.

Example request:

```text
Use the Architecture Trade-off Analysis Skill.

Input:
- architecture-driver answers: requirements/architecture-drivers.md
- current repository: .
- repository revision: main@<commit>
- requested analysis: compare modular monolith, containerized services,
  and event-driven serverless configurations
- authorization: read-only; do not deploy or modify the target system

Produce:
1. normalized architecture drivers;
2. applicable architecture options and trade-offs;
3. assumptions and unknowns;
4. a Human decision record template;
5. after a target is accepted, a code-conformance assessment;
6. a separate validation and benchmark plan.
```

## Repository guide

- [Project scope](docs/project-scope.md) — current scope, boundaries, users, and non-goals.
- [Requirements](docs/requirements.md) — current functional and non-functional requirements.
- [Architecture classification](docs/architecture-classification.md) — independent dimensions and configuration rules.
- [Analysis methodology](docs/analysis-methodology.md) — current analysis phases and responsibility boundaries.
- [Resource efficiency model](docs/resource-efficiency-model.md) — units, formulas, scenarios, and cost rules.
- [Evidence model](docs/evidence-model.md) — evidence classes, findings, traceability, and confidence.
- [Input/output contract](docs/input-output-contract.md) — current supported input and output shapes.
- [Core architecture-driver questionnaire](questionnaires/nfr-core-v1.md) — versioned plain-text question-bank fixture.
- [Requirements-only example](examples/minimal-requirements-only/README.md) — questionnaire-driven input without a source repository.
- [Acceptance criteria](docs/acceptance-criteria.md) — definition of ready for implementation and release.
- [Development roadmap](docs/development-roadmap.md) — proposed implementation phases.
- [Expected feature adjustment](FEATURE.md) — proposed questionnaire-first workflow and staged assessment capabilities.
- [Initial Skill contract](skills/analyze-architecture-tradeoffs/SKILL.md) — current runtime instructions and progressive-disclosure references.

## Design principles

- Start from explicit architecture drivers, not generic architecture fashion.
- Keep the question bank, normalized answers, recommendations, Human decisions, code findings, and runtime results as separate artifacts.
- Compare architecture configurations, not isolated labels such as “microservices” or “serverless”.
- Keep configured, observed, measured, calculated, simulated, billing, and unknown values distinct.
- Prefer deterministic scripts for question selection, formulas, transformation, schema validation, and reproducibility.
- Never force an inapplicable alternative or rank architectures with an unsupported single score.
- Preserve source references, assumptions, limitations, and validation requirements for every material finding.
- Keep the analyzed repository and environment read-only unless the user explicitly authorizes a change.

## Expected analysis artifacts

The proposed workflow may produce:

- `architecture-drivers.md` — normalized requirements and constraints;
- `questionnaire-session.md` — question IDs, answers, clarifications, and provenance;
- `architecture-options.md` — candidate configurations and applicability;
- `architecture-decision.md` — Human decision and rationale;
- `code-architecture-assessment.md` — current-code conformity and gaps;
- `runtime-validation-plan.md` — test scenarios, metrics, and acceptance criteria;
- `runtime-validation-report.md` — actual authorized measurements;
- `evidence-register.md` — claims, evidence classes, references, and limitations.

The existing artifact names in [input/output contract](docs/input-output-contract.md) remain available during the transition. Machine-readable JSON or CSV may accompany Markdown artifacts when deterministic reuse requires it.

## Review gate

The current deliverable stops before provider/LLM semantic interpretation and
provider pricing adapters. Runtime execution remains a separate explicitly
authorized operation; reviewers should approve or correct the purpose,
questionnaire contract, evidence model, Human decision boundary, risks, and
roadmap before broader capabilities or target benchmarks are added.

The pre-existing `LICENSE` file is preserved. This initialization does not select, change, or extend an OSS license.
