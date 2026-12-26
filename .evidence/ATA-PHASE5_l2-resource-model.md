---
record_id: "ATA-PHASE5"
topic: "l2-resource-model"
record_status: "ended"
started_at: "2026-12-26T02:21:48Z"
ended_at: "2026-12-26T02:23:39Z"
decision_count: 1
---

# Decision Evidence

**Task ID:** ATA-PHASE5<br>
**Started:** 2026-12-26T02:21:48Z<br>
**Author:** Codex<br>
**Workflow:** agentic<br>
**Capture Mode:** standard

## DEC-001 - Explicit-input L2 resource modeling

**Status:** validated<br>
**Trigger:** human<br>
**Recorded:** 2026-12-26T02:25:00Z<br>
**Impact:** high

### Context and interpretation

The roadmap requires L2 resource profiles, normalized observations, formulas,
workload scenarios, sensitivity ranges, and cost-term composition while keeping
allocation, usage, and billing quantities separate.

**Interpreted requirement:** Implement a deterministic model over explicit JSON
inputs and preserve uncertainty whenever required inputs are absent.

### Input evidence

- [observed] `AGENTS.md` -> deterministic formulas, unit conversion, evidence classes, and no invented values.
- [observed] `docs/resource-efficiency-model.md` -> allocation/usage/billing layers, canonical units, formulas, scenarios, and cost terms.
- [observed] `docs/development-roadmap.md` -> Phase 5 L2 resource modeling scope.

### Constraints

- Do not infer runtime usage or provider billing rules from source structure.
- Convert only compatible declared units.
- Preserve source references and evidence classes for observations and calculations.
- Keep missing duration, workload, and cost inputs visible as limitations.

### Alternatives and trade-offs

#### Explicit-input deterministic model

- Benefits: reproducible formulas, clear provenance, and safe separation of allocation, usage, and billing.
- Costs or risks: requires supplied resource/workload/cost inputs and cannot discover runtime values by itself.
- Disposition: selected
- Reason: satisfies the L2 contract without fabricating values or provider-specific pricing.

#### Source-derived resource estimation

- Benefits: could produce a result when no resource record is supplied.
- Costs or risks: source structure does not establish actual resource usage, capacity, or billing.
- Disposition: rejected
- Reason: violates the evidence boundary for this phase.

#### Provider pricing adapter

- Benefits: could add price calculations for a named provider.
- Costs or risks: prices, billing minimums, and service limits are external and time-varying.
- Disposition: deferred
- Reason: provider pricing remains optional and must be supplied or separately validated.

### Decision

**Selected:** Explicit-input deterministic model<br>
**Rationale:** The model produces calculated outputs only from supplied inputs,
keeps observation layers distinct, and reports unresolved terms instead of
substituting defaults.

### Assumptions and uncertainty

- Assumption: supplied observations use comparable scope and time windows when a utilization formula is requested.
- Uncertainty: the helper does not verify that a supplied measured usage record is representative.
- Uncertainty: provider billing semantics and external operational costs remain outside the model unless supplied as terms.

### Outcome

**Resulting action:** Add resource-profile, workload-scenario, and resource-model
schemas; add deterministic unit conversion/formula/cost logic; add fixture tests
and documentation.<br>
**Observed result:** The fixture produced a generated L2 model with separate
allocation, usage, and billing layers, five calculations, cost-per-workload
composition, and normalized sensitivity ranges.

### Validation evidence

- [verified] `python -m unittest discover -s tests -p "test_*.py" -v` -> 30 tests passed.
- [verified] resource-model CLI fixture -> `generated`, `L2`, 1 profile, 1 scenario, 5 calculations.
- [verified] JSON parse check -> 12 schema files parsed.
- [verified] `git diff --check` -> no whitespace errors.

### Traceability

**Source references:** `AGENTS.md`; `docs/resource-efficiency-model.md`; `docs/development-roadmap.md`<br>
**Affected artifacts:** `schemas/resource-model.schema.json`; `schemas/resource-profile.schema.json`; `schemas/workload-scenario.schema.json`; `skills/analyze-architecture-tradeoffs/scripts/model_resource_efficiency.py`; `tests/test_resource_model.py`; related documentation<br>
**Supersedes:** (none)<br>
**Superseded by:** (none)

---
