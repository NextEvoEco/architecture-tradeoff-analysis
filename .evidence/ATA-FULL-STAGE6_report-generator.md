---
record_id: "ATA-FULL-STAGE6"
topic: "report-generator"
record_status: "ended"
started_at: "2026-12-27T00:44:00Z"
ended_at: "2026-12-27T00:48:27Z"
decision_count: 1
---

# Decision Evidence

**Task ID:** ATA-FULL-STAGE6<br>
**Started:** 2026-12-27T00:44:00Z<br>
**Author:** Codex<br>
**Workflow:** Full ATA product implementation<br>
**Capture Mode:** decision-contract-officer

## DEC-001 - Define the report projection boundary

**Status:** applied<br>
**Trigger:** human<br>
**Recorded:** 2026-12-27<br>
**Impact:** medium

### Context and interpretation

The executable pipeline produces a canonical JSON envelope, but users need
reviewable Markdown and reusable CSV projections. Reporting must not become a
second interpretation engine or silently alter evidence.

**Interpreted requirement:** Add a deterministic provider-neutral report
generator that projects the envelope into summary, option, evidence, findings,
runtime, and manifest artifacts while preserving Human decision state,
limitations, and evidence classes.

### Input evidence

- [observed] `schemas/analysis-output.schema.json` — the JSON envelope is the canonical stage output.
- [observed] `docs/input-output-contract.md` — expected Markdown, JSON, and CSV deliverables and stable artifact names.
- [observed] evidence model and runtime report schemas — evidence classes, measured metrics, billing quantities, and limitations must remain visible.

### Constraints

- Do not rank or score architecture options.
- Do not interpret free text or change evidence classes.
- Keep source JSON canonical and report files as deterministic projections.
- Validate the report manifest before returning CLI success.

### Alternatives and trade-offs

#### Generate reports through an LLM narrative step

- Benefits: more fluent prose.
- Costs or risks: altered claims, omitted limitations, non-reproducible language, and hidden ranking.
- Disposition: rejected.
- Reason: Reporting should preserve evidence, not reinterpret it.

#### Generate deterministic Markdown, CSV, and a manifest from the envelope

- Benefits: reproducible review artifacts, machine reuse, stable links, and clear provenance.
- Costs or risks: presentation is bounded and may require future templates for specialized audiences.
- Disposition: selected.
- Reason: It satisfies review and reuse needs without adding semantic or provider behavior.

#### Emit only the source JSON envelope

- Benefits: minimal implementation.
- Costs or risks: poor human review and no stable tabular projections for downstream use.
- Disposition: rejected.
- Reason: It does not complete the requested product-facing deliverables.

### Decision

**Selected:** deterministic provider-neutral report projection<br>
**Rationale:** Markdown presents the decision boundary and evidence register;
CSV preserves options, findings, and runtime criteria; the report manifest
records every generated file and limitations.

### Assumptions and uncertainty

- Assumption: The output envelope remains the canonical source for future report
  templates.
- Uncertainty: Provider-specific pricing and organization-specific report
  templates need separate adapters.

### Outcome

**Resulting action:** Added `generate_analysis_report.py`,
`report-manifest.schema.json`, fixture-backed tests, and documentation.<br>
**Observed result:** CLI generation produced six report files for a
requirements-only envelope and the manifest validated successfully.

### Validation evidence

- [measured] `python -m unittest discover -s tests -p 'test_*.py'` — 69 tests passed.
- [measured] CLI pipeline plus report generation plus `validate_contract.py` — generated report manifest valid.
- [observed] `tests/test_report_generator.py` — Human decision boundary, limitations, findings, measured runtime projection, CSV, and no-ranking behavior are covered.
- [observed] `git diff --check` — no whitespace errors.

### Traceability

**Source references:** analysis output schema, input/output contract, evidence model, runtime report schema, `tests/test_report_generator.py`<br>
**Affected artifacts:** report generator, report manifest schema, README, Skill scripts guide, roadmap, input/output contract, changelog<br>
**Supersedes:** none<br>
**Superseded by:** none

---
