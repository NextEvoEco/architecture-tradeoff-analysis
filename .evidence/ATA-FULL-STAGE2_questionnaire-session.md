---
record_id: "ATA-FULL-STAGE2"
topic: "questionnaire-session"
record_status: "ended"
started_at: "2026-12-27T00:05:30Z"
ended_at: "2026-12-27T00:09:20Z"
decision_count: 1
---

# Decision Evidence

**Task ID:** ATA-FULL-STAGE2<br>
**Started:** 2026-12-27T00:05:30Z<br>
**Author:** Codex<br>
**Workflow:** Full ATA product implementation<br>
**Capture Mode:** decision-contract-officer

## DEC-001 - Define the questionnaire-session interpretation boundary

**Status:** applied<br>
**Trigger:** human<br>
**Recorded:** 2026-12-27<br>
**Impact:** high

### Context and interpretation

The question bank must remain stable across conversations, answer files, and
model changes. The existing normalizer is intentionally structural and does
not infer semantic requirements from prose.

**Interpreted requirement:** Add one canonical session contract for file and
conversation inputs, preserve provenance and clarification history, and use a
controlled interpretation boundary that never invents semantic requirements.

### Input evidence

- [observed] `questionnaires/nfr-core-v1.md` — eight canonical questions with stable IDs, answer types, follow-ups, and completion conditions.
- [observed] `normalize_architecture_drivers.py` — existing file normalizer and normalized driver contract.
- [observed] `requirements.md` — question stability, conversation/file parity, provenance, ambiguity, and clarification requirements.

### Constraints

- Ask only canonical questions from the versioned question bank.
- Preserve original text, normalized value, source references, ambiguity, and clarification history.
- Do not use an LLM or infer workload, price, capacity, or runtime facts in this deterministic stage.
- Keep file-based normalized drivers identical to the existing normalizer output.

### Alternatives and trade-offs

#### Use a separate conversation-only format

- Benefits: small implementation surface.
- Costs or risks: file and conversation results could drift and later stages would need two contracts.
- Disposition: rejected.
- Reason: It violates the requirement that both input modes produce the same normalized driver contract.

#### Add one session contract around the existing normalizer

- Benefits: stable question identity, one provenance model, and exact file parity while enabling controlled conversation capture.
- Costs or risks: semantic interpretation beyond the controlled boundary remains a later adapter concern.
- Disposition: selected.
- Reason: It preserves deterministic behavior and makes model changes unable to silently change the canonical question set.

#### Ask an LLM to generate and interpret questions dynamically

- Benefits: broader natural-language coverage.
- Costs or risks: question wording, IDs, and normalization can drift across models and runs; fabricated facts could enter the analysis.
- Disposition: rejected for this stage.
- Reason: The project explicitly requires pre-stored plain-text questions and reproducible normalization.

### Decision

**Selected:** canonical questionnaire-session contract with controlled choice-or-text interpretation<br>
**Rationale:** File and conversation input share canonical ordering and output
provenance. Choice questions accept only exact leading `yes`, `no`, or
`unknown`; free text is normalized without semantic guessing.

### Assumptions and uncertainty

- Assumption: Provider/LLM semantic interpretation can be added later behind a
  separate adapter without changing the session contract.
- Uncertainty: Domain-specific follow-ups may need versioned questionnaire
  extensions, which must not be silently added to the core question bank.

### Outcome

**Resulting action:** Added `capture_questionnaire_session.py`,
`questionnaire-session.schema.json`, fixture-backed tests, and documentation.<br>
**Observed result:** File sessions preserve exact normalized-driver parity;
conversation sessions preserve canonical order and mark unrecognized choices
as `needs_clarification`.

### Validation evidence

- [measured] `python -m unittest discover -s tests -p 'test_*.py'` — 57 tests passed.
- [measured] CLI session generation followed by `validate_contract.py` — session artifact valid against `questionnaire-session.schema.json`.
- [observed] `tests/test_questionnaire_session.py` — parity, canonical order, provenance, ambiguity, unknown-ID rejection, and interactive capture are covered.
- [observed] `git diff --check` — no whitespace errors.

### Traceability

**Source references:** `questionnaires/nfr-core-v1.md`, `normalize_architecture_drivers.py`, `requirements.md`, `tests/test_questionnaire_session.py`<br>
**Affected artifacts:** session helper, session schema, Skill documentation, roadmap, input/output contract, changelog<br>
**Supersedes:** none<br>
**Superseded by:** none

---
