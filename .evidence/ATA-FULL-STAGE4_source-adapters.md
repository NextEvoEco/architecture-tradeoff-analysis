---
record_id: "ATA-FULL-STAGE4"
topic: "source-adapters"
record_status: "ended"
started_at: "2026-12-27T00:24:00Z"
ended_at: "2026-12-27T00:30:19Z"
decision_count: 1
---

# Decision Evidence

**Task ID:** ATA-FULL-STAGE4<br>
**Started:** 2026-12-27T00:24:00Z<br>
**Author:** Codex<br>
**Workflow:** Full ATA product implementation<br>
**Capture Mode:** decision-contract-officer

## DEC-001 - Extend read-only source adapters and expose static classification

**Status:** applied<br>
**Trigger:** human<br>
**Recorded:** 2026-12-27<br>
**Impact:** medium

### Context and interpretation

The original source inventory covered a small set of dependency manifests and
file kinds. A usable architecture analysis product needs broader repository
coverage while remaining provider-neutral, read-only, and conservative about
semantic conclusions.

**Interpreted requirement:** Add deterministic adapters for common package,
deployment, infrastructure, and CI artifacts and expose a source-only static
classification hook that can operate before a Human target decision.

### Input evidence

- [observed] `discover_source_inventory.py` — existing file-kind, manifest, dependency, configuration, and exclusion contract.
- [observed] `assess_code_architecture.py` — bounded eight-dimension marker rules and component grouping already used for target comparison.
- [observed] `schemas/source-inventory.schema.json` and existing fixture — source metadata and provenance must remain compatible.

### Constraints

- Never execute source code, build tools, package managers, or deployment tools.
- Preserve relative paths, revisions, line references, and evidence classes.
- Treat marker-derived values as `inferred` and absent coverage as `unknown`.
- Do not claim a complete semantic architecture parser or runtime behavior.

### Alternatives and trade-offs

#### Add provider-specific parsers and deployment execution

- Benefits: potentially richer live context.
- Costs or risks: provider lock-in, side effects, credentials, and unauthorized target changes.
- Disposition: rejected.
- Reason: It violates the read-only and provider-neutral product boundary.

#### Extend deterministic inventory adapters and reuse bounded marker rules

- Benefits: broader useful coverage, reproducible outputs, no external dependency, and shared source-reference behavior.
- Costs or risks: unsupported syntax remains unknown and regex/XML-lite parsing is not semantic completeness.
- Disposition: selected.
- Reason: It provides a safe incremental source layer with explicit limitations.

#### Infer architecture only from file names without content references

- Benefits: simple implementation.
- Costs or risks: weak traceability and false confidence from naming conventions.
- Disposition: rejected.
- Reason: Material classifications need source references and a stated evidence boundary.

### Decision

**Selected:** broader deterministic source adapters plus a bounded static L1 classification contract<br>
**Rationale:** The inventory now recognizes common ecosystems and deployment
artifacts; the classification hook reuses tested marker logic and preserves
line-level references without requiring a target decision.

### Assumptions and uncertainty

- Assumption: Declared manifest values are observations of repository text, not
  proof that a dependency is installed or used at runtime.
- Uncertainty: Unsupported build systems, generated configuration, and dynamic
  deployment composition remain explicit limitations.

### Outcome

**Resulting action:** Extended source inventory adapters, added
`classify_source_architecture.py`, added
`architecture-classification.schema.json`, integrated classification into the
orchestrator, and added adapter fixtures/tests.<br>
**Observed result:** The fixture matrix detects Maven, NuGet, Gradle,
Terraform/deployment, and CI artifacts; the source fixture produces eight L1
dimension records.

### Validation evidence

- [measured] `python -m unittest discover -s tests -p 'test_*.py'` — 63 tests passed.
- [measured] CLI classification followed by `validate_contract.py` — valid `architecture-classification.schema.json` artifact.
- [observed] `tests/test_source_adapters.py` — secret exclusion, manifest matrix, dependency ecosystems, deployment/CI kinds, bounded evidence classes, and contract validation are covered.
- [observed] `git diff --check` — no whitespace errors.

### Traceability

**Source references:** `discover_source_inventory.py`, `assess_code_architecture.py`, `tests/test_source_adapters.py`, `schemas/source-inventory.schema.json`<br>
**Affected artifacts:** inventory adapters, static classification script/schema, orchestrator, output schema, documentation<br>
**Supersedes:** none<br>
**Superseded by:** none

---
