---
record_id: "ATA-PHASE3"
topic: "read-only-source-discovery"
record_status: "ended"
started_at: "2026-12-25T11:59:32Z"
ended_at: "2026-12-25T12:10:54Z"
decision_count: 1
---

# Decision Evidence

**Task ID:** ATA-PHASE3<br>
**Started:** 2026-12-25T11:59:32Z<br>
**Author:** Codex<br>
**Workflow:** agentic<br>
**Capture Mode:** standard

## DEC-001 - Bounded Phase 3 source discovery scope

**Status:** validated<br>
**Trigger:** agent<br>
**Recorded:** 2026-12-25T12:10:06Z<br>
**Impact:** high

### Context and interpretation

The user requested continuation after the Phase 2 Human decision gate was
committed and pushed. The roadmap identifies Phase 3 as read-only source
discovery before code assessment. The request was interpreted as authorization
for a bounded Phase 3 increment: deterministic repository inventory,
dependency/configuration discovery, stable source references, and basic JSON
artifact generation, without semantic architecture classification or target
system mutation.

**Interpreted requirement:** Add a reproducible, read-only source inventory
capability that preserves observed paths, declared dependencies, configuration
artifacts, exclusions, revision state, and explicit limitations.

### Input evidence

- [observed] current user request -> requested continuation after the previous push.
- [observed] `docs/development-roadmap.md` -> Phase 3 requires repository inventory, dependency/configuration discovery, source references, stable IDs, and basic artifact generation without target-system mutation.
- [observed] `docs/project-scope.md` -> source-only analysis may produce static discovery while runtime behavior remains unknown.
- [observed] `AGENTS.md` -> preserve source references and evidence classes, do not invent values, and do not modify the analyzed repository.

### Constraints

- Read the supplied repository only; do not execute source code or modify it.
- Preserve relative paths, stable IDs, source references, and supplied revision state.
- Treat omitted revision and unsupported/unreadable data as unknown or limitations.
- Exclude sensitive filenames and common generated/VCS directories without reading their contents.
- Do not infer a complete architecture classification or claim code conformity.

### Alternatives and trade-offs

#### Bounded deterministic metadata inventory

- Benefits: Reproducible source evidence, stable references, explicit exclusions, and a safe foundation for later code assessment.
- Costs or risks: Limited dependency parser coverage and no semantic component or architecture classification.
- Disposition: selected
- Reason: Satisfies the Phase 3 contract while preserving read-only and evidence boundaries.

#### Full source-based code assessment engine

- Benefits: Could compare an accepted target with current source immediately.
- Costs or risks: Requires semantic architecture rules, finding contracts, target-decision integration, and broader language adapters.
- Disposition: deferred
- Reason: It belongs to Phase 4 and would expand beyond the bounded source-discovery scope.

#### Status-only response

- Benefits: No implementation risk.
- Costs or risks: Does not advance the requested continuation or provide the required source artifact.
- Disposition: rejected
- Reason: A metadata-only helper can be implemented and validated without touching a target system.

### Decision

**Selected:** Bounded deterministic metadata inventory<br>
**Rationale:** This option establishes the smallest reproducible source-evidence
layer needed before code assessment, while ensuring that hashes are labeled as
calculated, paths and declarations as observed, missing revision as unknown,
and sensitive/generated exclusions as explicit limitations.

### Assumptions and uncertainty

- Assumption: The user's request to continue authorizes the next roadmap phase after the pushed Phase 2 commit.
- Assumption: A provider- and language-neutral inventory with a small set of deterministic manifest parsers is appropriate for the first Phase 3 increment.
- Uncertainty: Broader language/package-manager coverage and semantic architecture classification remain unvalidated.
- Uncertainty: No real target repository was supplied for this increment; validation uses a controlled fixture only.

### Outcome

**Resulting action:** Add `discover_source_inventory.py`,
`source-inventory.schema.json`, source-discovery fixtures and tests, output
contract integration, Skill instructions, and roadmap/documentation updates.<br>
**Observed result:** The helper reports five fixture files, two npm dependency
entries, three configuration artifacts, and one explicitly excluded sensitive
path without modifying the fixture repository. Code assessment and runtime
validation remain unimplemented.

### Validation evidence

- [verified] `python -m unittest discover -s tests -p "test_*.py" -v` -> 20 tests passed.
- [verified] `python -m py_compile ...` -> all four deterministic helpers compiled successfully.
- [verified] discovery CLI fixture run -> `completed`, 5 files, 2 dependencies, 3 configurations, 1 exclusion.
- [verified] JSON parse check -> all eight schema files parsed successfully.
- [verified] local schema reference check -> all external local `$ref` targets resolved.
- [verified] relative Markdown link check -> 25 links resolved.
- [verified] `git diff --check` -> no whitespace errors.
- [observed] fixture assertions -> stable output, unknown revision handling, sensitive path exclusion, and explicit scope exclusion passed.

### Traceability

**Source references:** `AGENTS.md`; `docs/development-roadmap.md`; `docs/project-scope.md`; `docs/input-output-contract.md`; `schemas/analysis-input.schema.json`<br>
**Affected artifacts:** `schemas/source-inventory.schema.json`; `schemas/analysis-output.schema.json`; `skills/analyze-architecture-tradeoffs/scripts/discover_source_inventory.py`; `tests/test_source_discovery.py`; `tests/fixtures/source-discovery/`; `README.md`; `skills/analyze-architecture-tradeoffs/SKILL.md`; related documentation<br>
**Supersedes:** (none)<br>
**Superseded by:** (none)

---
