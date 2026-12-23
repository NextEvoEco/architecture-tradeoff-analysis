---
record_id: "ATA-FEATURE-001"
topic: "requirements-driven-architecture"
record_status: "ended"
started_at: "2026-12-23T06:49:20Z"
ended_at: "2026-12-23T07:02:23Z"
decision_count: 1
---

# Decision Evidence

**Task ID:** ATA-FEATURE-001<br>
**Started:** 2026-12-23T06:49:20Z<br>
**Author:** Codex<br>
**Workflow:** agentic<br>
**Capture Mode:** standard

## DEC-001 - requirements-driven-four-stage-workflow

**Status:** applied<br>
**Trigger:** human<br>
**Recorded:** 2026-12-23<br>
**Impact:** high

### Context and interpretation

The requested feature changes ATA from a primarily source-first analysis to a workflow that starts from stable architecture drivers, generates architecture options, waits for a Human decision, assesses current code, and validates selected claims in an authorized runtime environment.

**Interpreted requirement:** Make the four-stage workflow and versioned plain-text question bank part of the specification, while keeping the analysis engine and benchmark executor deferred.

### Input evidence

- [observed] `FEATURE.md` — defines the requirements-driven workflow, question-bank contract, Human decision gate, code assessment, runtime validation, and acceptance criteria.
- [observed] User request — asked to apply the feature definition to the project.
- [observed] `AGENTS.md` — requires specification changes to update relevant documents, schemas, examples, acceptance criteria, and test-plan entries.

### Constraints

- Preserve provider, language, framework, and model neutrality.
- Keep question selection stable and reviewable across model changes.
- Do not treat a recommendation as a Human decision.
- Do not claim runtime behavior from requirements or source-only evidence.
- Keep implementation and benchmark execution deferred until review approval.

### Alternatives and trade-offs

#### Keep the source-first workflow

- Benefits: smaller contract change and reuse of existing discovery phases.
- Costs or risks: requirements-only architecture design remains unsupported and the question set can remain model-dependent.
- Disposition: rejected
- Reason: does not implement the requested feature purpose.

#### Add a requirements questionnaire without changing the downstream contract

- Benefits: adds a stable input surface with less schema work.
- Costs or risks: recommendation, Human decision, code assessment, and runtime validation remain conflated or implicit.
- Disposition: rejected
- Reason: fails to preserve the requested stage boundaries and evidence handoffs.

#### Apply the four-stage workflow with a versioned question bank and explicit decision state

- Benefits: supports requirements-only, source-only, and combined modes; preserves traceability; creates a clear Human gate; and separates static code assessment from runtime validation.
- Costs or risks: requires new input/output fields, schemas, fixtures, and implementation phases.
- Disposition: selected
- Reason: directly satisfies `FEATURE.md` while keeping implementation reversible and reviewable.

### Decision

**Selected:** Requirements-driven four-stage workflow with versioned architecture-driver questionnaire<br>
**Rationale:** The workflow makes architecture recommendations reproducible and keeps Human decisions, code findings, and runtime measurements distinguishable.

### Assumptions and uncertainty

- Assumption: Markdown is an acceptable human-reviewable plain-text questionnaire format.
- Assumption: Existing L1-L4 labels can remain as evidence maturity while workflow stages are modeled separately.
- Uncertainty: The eventual question runner, answer normalizer, and schema-validation implementation are not implemented.
- Uncertainty: Runtime validation remains planned and unauthorized until a later implementation phase.

### Outcome

**Resulting action:** Updated project scope, input/output contract, methodology, requirements, acceptance criteria, roadmap, Skill contract, evidence model, schemas, examples, questionnaire fixtures, test plan, and changelog.<br>
**Observed result:** The specification now documents requirements-only, source-only, and combined modes, plus explicit recommendation, Human decision, code assessment, and runtime validation artifacts.

### Validation evidence

- [observed] `FEATURE.md` — feature requirements were used as the change checklist.
- [verified] PowerShell JSON parsing — all repository JSON files parsed successfully.
- [verified] Schema reference check — every local `$ref` in `schemas/*.json` resolves to an existing file.
- [verified] Input fixture context check — requirements-only and source-only manifests each contain a valid analysis context, scope, and authorization section.
- [verified] Markdown link check — all relative Markdown links resolve to existing local files.
- [verified] `git diff --check` — passed.

### Traceability

**Source references:** `FEATURE.md`; `AGENTS.md`; current user request<br>
**Affected artifacts:** `README.md`; `CHANGELOG.md`; `FEATURE.md`; `docs/project-scope.md`; `docs/input-output-contract.md`; `docs/analysis-methodology.md`; `docs/requirements.md`; `docs/acceptance-criteria.md`; `docs/development-roadmap.md`; `docs/evidence-model.md`; `skills/analyze-architecture-tradeoffs/SKILL.md`; `schemas/*`; `questionnaires/*`; `examples/*`; `tests/README.md`<br>
**Supersedes:** (none)<br>
**Superseded by:** (none)
