---
record_id: "ATA-FULL-STAGE3"
topic: "analysis-orchestrator"
record_status: "ended"
started_at: "2026-12-27T00:12:00Z"
ended_at: "2026-12-27T00:22:01Z"
decision_count: 1
---

# Decision Evidence

**Task ID:** ATA-FULL-STAGE3<br>
**Started:** 2026-12-27T00:12:00Z<br>
**Author:** Codex<br>
**Workflow:** Full ATA product implementation<br>
**Capture Mode:** decision-contract-officer

## DEC-001 - Compose the executable ATA pipeline

**Status:** applied<br>
**Trigger:** human<br>
**Recorded:** 2026-12-27<br>
**Impact:** high

### Context and interpretation

The repository had deterministic stage helpers but no single executable
workflow that validated manifests, carried the Human decision gate, and
returned a consistent partial-result envelope.

**Interpreted requirement:** Build a provider-neutral orchestrator that
composes existing deterministic helpers, validates every contract boundary,
writes only output artifacts, and blocks later stages until a Human target
decision is recorded.

### Input evidence

- [observed] `schemas/analysis-input.schema.json` and `schemas/analysis-output.schema.json` — input and envelope contracts require explicit modes, authorization, artifacts, limitations, and maturity.
- [observed] existing Phase 1 through Phase 9 scripts — deterministic functions already expose normalization, recommendation, decision recording, inventory, assessment, modeling, simulation, planning, and research proposal capabilities.
- [observed] `record_architecture_decision.py` and `plan_runtime_validation.py` — accepted/modified decisions are the explicit gate for later stages; unaccepted decisions remain blocked.

### Constraints

- Do not create a Human decision automatically.
- Do not execute the analyzed repository or claim runtime measurements.
- Preserve valid partial outputs when source, decision, resource, simulation, or research evidence is absent.
- Resolve paths relative to the manifest and write only to the declared output directory.
- Validate the input and every generated artifact with the repository contract validator.

### Alternatives and trade-offs

#### Keep users responsible for manually chaining scripts

- Benefits: no orchestration code.
- Costs or risks: stage boundaries and decision gates can be skipped; outputs drift and partial results are harder to audit.
- Disposition: rejected.
- Reason: It does not provide a complete executable product workflow.

#### Build a provider-neutral deterministic orchestrator over existing helpers

- Benefits: reusable contracts, explicit gating, reproducible stage composition, and safe partial results without a provider dependency.
- Costs or risks: semantic discovery and external runtime execution remain separate capabilities.
- Disposition: selected.
- Reason: It completes the deterministic product core while preserving the project's evidence and authorization boundaries.

#### Let an agent dynamically decide which stages to run and accept targets

- Benefits: flexible automation.
- Costs or risks: silent scope expansion, non-reproducible decisions, and violation of Human review and no-fabricated-claims rules.
- Disposition: rejected.
- Reason: Architecture acceptance and runtime authorization are explicit Human-owned states.

### Decision

**Selected:** manifest-driven deterministic orchestration with contract gates<br>
**Rationale:** The pipeline normalizes inputs, creates bounded options,
records an optional Human decision, runs source assessment only when unlocked,
and emits a valid envelope for both requirements-only and combined analysis.

### Assumptions and uncertainty

- Assumption: Existing helper schemas remain the contracts consumed by the
  orchestrator.
- Uncertainty: Broader semantic option discovery and language/provider adapters
  need separate stages and must not be inferred from this orchestrator.

### Outcome

**Resulting action:** Added `run_architecture_analysis.py`, expanded input and
output contracts for recorded decision paths/full decision artifacts, and
added combined pipeline fixtures and tests.<br>
**Observed result:** Requirements-only runs stop at a proposed Human gate;
combined fixture runs execute static assessment, resource modeling, simulation,
runtime plan generation, and deferred research proposal generation.

### Validation evidence

- [measured] `python -m unittest discover -s tests -p 'test_*.py'` — 60 tests passed.
- [measured] requirements-only orchestrator test — valid L1 envelope with proposed decision and blocked runtime plan.
- [measured] combined orchestrator test — valid L3 envelope with accepted decision, generated code assessment, planned runtime validation, simulation, resource profiles, and research extension.
- [observed] `tests/fixtures/orchestrator/combined-input.json` — all stage inputs are explicit fixture paths and read-only authorization.
- [observed] `git diff --check` — no whitespace errors.

### Traceability

**Source references:** analysis input/output schemas, existing stage helpers, `tests/test_analysis_orchestrator.py`<br>
**Affected artifacts:** orchestrator, input/output schemas, fixture manifest, README, Skill scripts guide, roadmap, changelog<br>
**Supersedes:** none<br>
**Superseded by:** none

---
