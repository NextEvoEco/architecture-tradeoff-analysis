---
record_id: "ATA-FULL-STAGE1"
topic: "schema-validation"
record_status: "ended"
started_at: "2026-12-26T23:52:41Z"
ended_at: "2026-12-26T23:59:12Z"
decision_count: 1
---

# Decision Evidence

**Task ID:** ATA-FULL-STAGE1<br>
**Started:** 2026-12-26T23:52:41Z<br>
**Author:** Codex<br>
**Workflow:** Full ATA product implementation<br>
**Capture Mode:** decision-contract-officer

## DEC-001 - Select the contract validation implementation

**Status:** accepted<br>
**Trigger:** Generated ATA artifacts need deterministic contract diagnostics before later pipeline stages consume them.<br>
**Recorded:** 2026-12-27<br>
**Impact:** Adds a repository-local validation gate without changing analyzed repositories or adding a runtime dependency.

### Context and interpretation

The project requires schema validation, stable diagnostics, local references,
and conservative behavior in restricted environments. The installed Python
environment does not provide the `jsonschema` package.

**Interpreted requirement:** Implement the bounded JSON Schema vocabulary used
by ATA contracts as a dependency-free validator and keep unsupported draft
features explicit rather than silently treating them as validated.

### Input evidence

- [observed] `schemas/*.schema.json` — ATA contracts use local file references, local fragments, required properties, enums, conditionals, alternatives, and array/object constraints.
- [observed] `python` import check — the optional `jsonschema` package is unavailable in the current environment.
- [observed] `tests/test_*.py` — existing fixture contracts are deterministic and suitable for regression validation.

### Constraints

- Do not introduce a third-party dependency for the first executable stage.
- Preserve source-independent, provider-neutral behavior.
- Do not treat unsupported JSON Schema keywords as proof of full draft compliance.
- Validate generated artifacts without mutating analyzed repositories.

### Alternatives and trade-offs

#### Use the external `jsonschema` package

- Benefits: broad standards coverage and less local validator code.
- Costs or risks: unavailable in the current runtime and would introduce dependency/bootstrap variability.
- Disposition: rejected for this stage.
- Reason: It cannot execute reproducibly in the current repository environment without dependency installation.

#### Implement the ATA contract subset locally

- Benefits: deterministic, offline, dependency-free, and tailored to the repository's actual schemas.
- Costs or risks: requires explicit documentation of supported keywords and future extension when schemas expand.
- Disposition: selected.
- Reason: It satisfies the current contract gate while preserving a clear boundary around full JSON Schema support.

#### Skip instance validation until a later engine exists

- Benefits: no implementation cost.
- Costs or risks: later stages could consume malformed artifacts and diagnostics would be delayed.
- Disposition: rejected.
- Reason: It weakens reproducibility and makes stage failures harder to localize.

### Decision

**Selected:** dependency-free ATA contract-subset validator<br>
**Rationale:** The validator supports the schema constructs currently used by
ATA, emits stable machine-readable issue records, and has fixture-backed tests.

### Assumptions and uncertainty

- Assumption: ATA schemas continue to use the currently supported keyword
  subset during the next implementation stages.
- Uncertainty: future schemas may require additional draft features; those must
  be added with tests and documentation rather than silently ignored.

### Outcome

**Resulting action:** Added `validate_contract.py`,
`validation-report.schema.json`, regression tests, and documentation.<br>
**Observed result:** 53 repository unit tests passed; generated simulation,
runtime-plan, and research-extension artifacts validated; malformed instances
produced stable diagnostics.

### Validation evidence

- [measured] `python -m unittest discover -s tests -p 'test_*.py'` — 53 tests passed.
- [measured] `git diff --check` — no whitespace errors.
- [observed] `tests/test_schema_validation.py` — local references, fragments, conditionals, alternatives, required properties, enums, and validation-report shape are covered.

### Traceability

**Source references:** `schemas/*.schema.json`, `tests/test_schema_validation.py`, `skills/analyze-architecture-tradeoffs/scripts/validate_contract.py`<br>
**Affected artifacts:** validator script, validation-report schema, Skill documentation, roadmap, changelog<br>
**Supersedes:** none<br>
**Superseded by:** none

---
