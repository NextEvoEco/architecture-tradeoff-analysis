# Acceptance Criteria

The initialization specification is ready for implementation review when all criteria below are satisfied.

## Specification acceptance

- **AC-01** Scope states objective, users, boundaries, non-goals, maturity levels, and the human-review gate.
- **AC-02** Functional and non-functional requirements have stable IDs and cover discovery, classification, modeling, evidence, output, safety, portability, reproducibility, and auditability.
- **AC-03** Architecture classification separates application, interaction, execution, deployment, infrastructure, topology, state, and scaling dimensions.
- **AC-04** Resource modeling separates allocation, usage, and billing, defines canonical units and formulas, and preserves assumptions.
- **AC-05** Evidence model defines all seven evidence classes and the required fields for a material finding.
- **AC-06** Input/output contracts define requirements-only, source-only, and combined input modes, optional evidence, output envelope, artifact names, partial-result behavior, and failure behavior.
- **AC-07** Initial `SKILL.md` contains trigger conditions, question-bank rules, read-only rules, four-stage workflow, Human decision gate, maturity handling, output contract, and references to deferred detail.
- **AC-08** Schemas are valid JSON and express the stable input, output, architecture configuration, and finding shapes.
- **AC-09** Test strategy covers the question bank, requirements-only and combined modes, required architecture styles, evidence behavior, calculation correctness, missing information, reproducibility, bias prevention, decision gating, and negative cases.
- **AC-10** Roadmap separates questionnaire/requirements, recommendation, Human decision, code assessment, validation, benchmark, and research phases.
- **AC-11** No analysis engine, benchmark, target-system mutation, or remote repository operation is performed as part of specification work. Repository commits remain user-authorized source-control operations.
- **AC-12** Existing `LICENSE` is preserved and no new license choice is made.
- **AC-13** At least one versioned plain-text architecture-driver questionnaire fixture exists with stable question IDs and predefined follow-up rules.
- **AC-14** The input schema accepts architecture drivers without a source repository and rejects input that supplies neither architecture drivers nor a source boundary.
- **AC-15** The output contract separates architecture recommendations, Human decisions, code assessment, and runtime validation status.
- **AC-16** A requirements-only example demonstrates normalized architecture drivers and explicitly unknown code/runtime conclusions.

## Implementation-ready behavior

Before an implementation phase is accepted, automated checks must demonstrate:

- architecture classification correctness on the fixture matrix;
- source-reference traceability from report to finding to input;
- deterministic resource calculations with unit tests;
- explicit handling of missing data and assumptions;
- applicability/exclusion logic for alternatives;
- stable question selection and answer provenance;
- Human decision gating before code assessment or runtime validation;
- report/schema consistency and reproducibility;
- refusal to fabricate measurements or claim unexecuted validation.

## Human review questions

Reviewers should confirm the priority of L1/L2 capabilities, the permitted input sources, the first supported languages/platforms, the policy for sensitive evidence, the required machine-readable outputs, and whether benchmark execution will be a separate authorized tool or a later Skill phase.
