---
record_id: "ATA-PHASE1"
topic: "questionnaire-normalization"
record_status: "ended"
started_at: "2026-12-23T07:21:30Z"
ended_at: "2026-12-23T07:30:34Z"
decision_count: 1
---

# Decision Evidence

**Task ID:** ATA-PHASE1<br>
**Started:** 2026-12-23T07:21:30Z<br>
**Author:** Codex<br>
**Workflow:** agentic<br>
**Capture Mode:** standard

## DEC-001 - Phase 1 implementation boundary

**Status:** validated<br>
**Trigger:** agent<br>
**Recorded:** 2026-12-23T07:28:43Z<br>
**Impact:** medium

### Context and interpretation

The repository had a reviewed requirements-driven specification but no
executable questionnaire or answer normalizer. The user requested continuation
of unfinished work. The safe next increment was interpreted as the first
implementation phase, while preserving the documented review gate against an
analysis engine, benchmark execution, or target-system mutation.

**Interpreted requirement:** Implement deterministic file-based normalization of
the versioned questionnaire and answer file, with explicit provenance,
unknowns, and clarification items.

### Input evidence

- [observed] `AGENTS.md` -> the initialization review gate excludes the analysis engine, benchmarks, and target-system mutation without explicit scope approval.
- [observed] `docs/development-roadmap.md` -> Phase 1 defines questionnaire normalization, provenance, and unknown handling before recommendation and source-assessment phases.
- [observed] current user request -> continue unfinished repository work.

### Constraints

- Preserve stable question IDs and canonical questionnaire wording.
- Keep normalization deterministic and provider/model agnostic.
- Do not invent workload, capacity, cost, or runtime values.
- Keep requirements normalization separate from architecture recommendation and runtime validation.

### Alternatives and trade-offs

#### Deterministic file-based normalizer

- Benefits: directly implements the next roadmap boundary, is reproducible, and can be verified without a target system.
- Costs or risks: does not capture conversational answers or interpret prose semantically.
- Disposition: selected
- Reason: satisfies the bounded Phase 1 contract while preserving later Human review and analysis boundaries.

#### Requirements-driven recommendation engine

- Benefits: would advance the final workflow more visibly.
- Costs or risks: would cross the documented Phase 1/review boundary and require unapproved option semantics and decision behavior.
- Disposition: rejected
- Reason: implementation scope is materially broader than the next safe increment and would make unsupported architecture claims easier to introduce.

#### Conversational questionnaire runner

- Benefits: supports the interactive input path described by the feature.
- Costs or risks: requires host/session integration and semantic interpretation rules that are not specified or verified.
- Disposition: deferred
- Reason: file normalization provides a stable contract first; conversation capture can target the same normalized representation later.

### Decision

**Selected:** Deterministic file-based questionnaire and answer normalization<br>
**Rationale:** This option delivers the smallest independently verifiable part
of Phase 1, keeps the plain-text questionnaire authoritative, and avoids
claiming that recommendations, code conformity, measurements, or benchmarks
exist before their contracts and authorization are implemented.

### Assumptions and uncertainty

- Assumption: The current Markdown questionnaire and answer-file format are the intended Phase 1 text contract.
- Uncertainty: Conversation capture and semantic answer interpretation still require a separate design and review.
- Uncertainty: Full JSON Schema instance validation is not available in the current environment and was not claimed.

### Outcome

**Resulting action:** Add the deterministic normalizer, a normalized fixture,
unit tests, and documentation for the implemented boundary.<br>
**Observed result:** The normalizer emits canonical question order, preserves
source line references, extracts only exact choice prefixes, and emits explicit
unknown and clarification records. Four unit tests pass.

### Validation evidence

- [verified] `python -m unittest discover -s tests -p 'test_*.py' -v` -> 4 tests passed.
- [verified] normalizer CLI plus `json.load` -> normalized JSON syntax passed.
- [verified] `git diff --check` -> no whitespace errors.
- [observed] `examples/minimal-requirements-only/architecture-drivers.json` -> deterministic fixture output exists.

### Traceability

**Source references:** `AGENTS.md`; `docs/development-roadmap.md`; `questionnaires/nfr-core-v1.md`; `examples/minimal-requirements-only/answers.md`<br>
**Affected artifacts:** `skills/analyze-architecture-tradeoffs/scripts/normalize_architecture_drivers.py`; `tests/test_questionnaire_normalization.py`; `examples/minimal-requirements-only/architecture-drivers.json`; related README/Skill/roadmap/changelog files<br>
**Supersedes:** (none)<br>
**Superseded by:** (none)

---
