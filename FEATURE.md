# Expected Feature Adjustment: Requirements-Driven Architecture Optimization

Status: Bounded implementation phases 1 through 9 complete; full analysis engine and deferred integrations remain planned
Owner: Architecture Trade-off Analysis maintainers
Scope: Specification and bounded deterministic helpers before the full analysis engine

## Objective

Reposition ATA from a primarily source-first architecture inventory workflow to a requirements-driven architecture solution optimization workflow.

The Skill should help a team:

1. capture architecture drivers through a stable questionnaire or requirements file;
2. generate and compare applicable architecture options;
3. obtain an explicit Human architecture decision;
4. compare the accepted target with the current codebase;
5. validate selected claims in an authorized runtime environment.

The workflow must remain provider-neutral, evidence-backed, reproducible, and explicit about uncertainty.

## Problem statement

If an LLM creates architecture questions from scratch during every run, question coverage and wording may change with the model, prompt, or execution context. Different runs may therefore analyze different requirements and produce results that cannot be compared reliably.

ATA needs a versioned, plain-text question bank and a stable answer contract. The LLM may explain questions, select predefined follow-ups, normalize answers, and identify ambiguity, but it must not silently replace the core question set.

## Proposed workflow

### Stage 1 — Architecture-driver elicitation

Provide a versioned question bank in Markdown or another reviewable plain-text format. Questions should cover non-functional requirements and other architecture drivers, including:

- performance, latency, throughput, and concurrency;
- scalability, elasticity, burst handling, and workload variation;
- availability, resilience, recovery, and data-loss tolerance;
- integration, protocols, contracts, compatibility, and failure handling;
- data consistency, state ownership, retention, and migration;
- security, privacy, compliance, audit, and residency;
- maintainability, deployability, observability, and team constraints;
- cost, sustainability, and operational boundaries;
- AI-specific model latency, token usage, quality, safety, and provider constraints when applicable.

Users may answer through an AI conversation or fill in a file. Both modes must produce the same normalized requirements representation.

### Stage 2 — Architecture recommendation analysis

Use normalized architecture drivers to generate multiple applicable Architecture Configurations. Each option must include:

- the dimensions and choices that define the configuration;
- requirements satisfied and not satisfied;
- benefits, costs, risks, and operational implications;
- migration or implementation implications when a current codebase exists;
- assumptions, unknowns, exclusions, and evidence requirements;
- a validation plan for claims not established by static evidence or calculation.

The output is a decision-support package. It is not a final architecture decision and must not produce an unsupported universal ranking.

### Human decision gate

The Human reviewer may accept, modify, reject, or defer an option. The accepted target architecture and rationale become explicit inputs to the next stages.

AI must not silently treat a recommendation as an accepted decision.

### Stage 3 — Code architecture assessment

Compare the accepted target architecture with the current source repository and revision. Classify findings as:

- implemented;
- partially implemented;
- missing;
- conflicting;
- unknown from available source evidence.

Each finding should preserve file paths, symbols, line ranges when available, repository revision, evidence class, assumptions, limitations, and suggested validation.

This stage is static or source-based unless separate runtime evidence is supplied. It must not claim measured performance, utilization, cost, capacity, or failure frequency from source structure alone.

### Stage 4 — Runtime validation

Use an explicit authorization and validation plan to test selected claims in an approved environment. Possible validation areas include:

- latency and throughput;
- peak, burst, sustained, and concurrent workload behavior;
- scale-out time and capacity boundaries;
- failure and recovery behavior;
- resource usage and idle allocation;
- downstream dependency limits;
- cost-model inputs and measured billing quantities.

The report must distinguish configured, observed, calculated, simulated, measured, and billing values. An unexecuted benchmark must never be reported as passed.

## Question-bank contract

Each canonical question should contain at least:

```text
question_id
questionnaire_version
category
question
purpose
answer_type
allowed_answers
follow_up_rules
output_fields
evidence_class
completion_condition
```

Example:

```markdown
## NFR-SCALE-001

Questionnaire version: 1.0.0
Category: scalability

Question:
Does the system need to scale out automatically when workload increases?

Purpose:
Determine whether elastic scaling is an architecture driver.

Answer type:
Choice: yes / no / unknown

Required follow-up when the answer is yes:
- Expected peak concurrency
- Acceptable scale-out time
- Expected burst duration
- Maximum acceptable request latency

Output fields:
- elastic_scaling_required
- peak_concurrency
- scale_out_time
- burst_duration
- latency_target
```

The conversational surface may make the wording easier to understand, but the canonical question ID and original wording must remain visible in the session record.

## Answer and provenance contract

Every answer should preserve:

- canonical question ID;
- original user answer;
- normalized value;
- unit and range when applicable;
- answer source: conversation, file, supplied document, or inferred;
- confidence or ambiguity;
- clarification history;
- timestamp and session identifier;
- questionnaire and Skill versions.

The normalized result should be reusable by the recommendation, code-assessment, and runtime-validation stages.

## Evidence and decision boundaries

The workflow must preserve these boundaries:

| Boundary                  | AI responsibility                                   | Human responsibility                                  |
| ------------------------- | --------------------------------------------------- | ----------------------------------------------------- |
| Question interpretation   | Explain and clarify the canonical question          | Confirm important meanings and constraints            |
| Requirement normalization | Map answers to structured fields and flag ambiguity | Confirm priorities, targets, and acceptable ranges    |
| Architecture options      | Generate applicable configurations and trade-offs   | Decide which option is accepted, changed, or rejected |
| Code assessment           | Trace source evidence and identify gaps             | Confirm scope and approve migration priorities        |
| Runtime validation        | Prepare or execute only authorized checks           | Authorize environment access and assess results       |
| Final decision            | Provide evidence and conditions                     | Own the architecture decision                         |

## Proposed artifacts

```text
questionnaires/<questionnaire-id>.md
questionnaires/CHANGELOG.md
architecture-drivers.md
questionnaire-session.md
architecture-options.md
architecture-decision.md
code-architecture-assessment.md
runtime-validation-plan.md
runtime-validation-report.md
evidence-register.md
```

Machine-readable schemas may accompany these Markdown artifacts after the text contract is reviewed. The plain-text representation remains the human-reviewable source.

## Acceptance criteria for this feature

- A user can answer the canonical questions through an AI conversation or an answer file.
- The same questionnaire version produces stable question IDs and output fields across supported runs.
- The AI cannot silently replace a canonical question with an invented question.
- Unclear answers create explicit clarification items or `unknown` values.
- Architecture recommendations cite the architecture drivers that caused each trade-off.
- A recommendation cannot become an accepted target architecture without a Human decision state.
- Code assessment compares the current repository with the accepted target and preserves source references.
- Runtime validation is a separate authorized stage and does not inherit unsupported claims from static analysis.
- Reports preserve evidence classes, assumptions, limitations, revisions, and validation status.
- No universal architecture ranking is required or implied.

## Non-goals

- Automatically deciding the final architecture.
- Claiming that one architecture style is universally superior.
- Treating a conversational paraphrase as a new canonical requirement.
- Inferring runtime measurements from configuration or source code alone.
- Modifying the analyzed repository, deployment, or production environment without authorization.
- Implementing the full analysis engine, benchmark runner, or provider adapters as part of this bounded implementation phase.

## Expected implementation sequence

1. Review and approve this feature definition.
2. Add the question-bank format and at least one NFR questionnaire fixture.
3. Extend the input contract to accept requirements-only, source-only, or combined analysis.
4. Add normalized architecture-driver output and validation rules.
5. Add Human decision states and accepted-target input.
6. Update recommendation, code-assessment, and runtime-validation artifact contracts.
7. Add positive and negative test fixtures for question stability, evidence boundaries, and decision gating.
8. Implement the recommendation and assessment engines only after the revised specification passes review and the relevant implementation scope is approved.
