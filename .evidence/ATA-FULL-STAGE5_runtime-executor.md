---
record_id: "ATA-FULL-STAGE5"
topic: "runtime-executor"
record_status: "ended"
started_at: "2026-12-27T00:31:00Z"
ended_at: "2026-12-27T00:42:33Z"
decision_count: 1
---

# Decision Evidence

**Task ID:** ATA-FULL-STAGE5<br>
**Started:** 2026-12-27T00:31:00Z<br>
**Author:** Codex<br>
**Workflow:** Full ATA product implementation<br>
**Capture Mode:** decision-contract-officer

## DEC-001 - Define the authorized runtime execution boundary

**Status:** applied<br>
**Trigger:** human<br>
**Recorded:** 2026-12-27<br>
**Impact:** high

### Context and interpretation

The product needs an executable L4 path, but the project must remain
read-only-by-default and must not mutate an analyzed repository or call a
target environment without explicit authorization. Runtime plans alone must
not be described as measurements.

**Interpreted requirement:** Implement a separate executor that requires plan
authorization, execution-input authorization, a declared sandbox, argv-only
commands, and an explicit caller flag; capture only actual command evidence and
keep billing quantities separate.

### Input evidence

- [observed] `schemas/runtime-validation-plan.schema.json` — plans preserve authorization and `authorized_not_executed` state.
- [observed] `requirements.md` — runtime checks require environment, revision, workload, metrics, acceptance criteria, explicit authorization, and no fabricated benchmark claims.
- [observed] `plan_runtime_validation.py` — existing plan helper does not execute commands or collect measurements.

### Constraints

- Use `shell=False` and explicit argv lists.
- Require a working directory inside a declared sandbox.
- Keep analyzed repositories and deployment environments outside the executor's write scope.
- Label emitted measurements `measured` only after actual command execution.
- Preserve configured/observed/calculated/simulated/measured/billing quantities as separate layers.

### Alternatives and trade-offs

#### Execute arbitrary shell scripts or remote deployment commands

- Benefits: broad benchmark compatibility.
- Costs or risks: command injection, hidden side effects, credentials, and target mutation.
- Disposition: rejected.
- Reason: It violates the explicit authorization and read-only-by-default boundary.

#### Add a sandboxed argv executor with an explicit measurement protocol

- Benefits: executable local validation, reproducible command boundary, bounded output, traceable measurements, and safe default behavior.
- Costs or risks: benchmark tools must emit the declared measurement records; provider metrics and pricing adapters remain separate.
- Disposition: selected.
- Reason: It provides a real executable L4 capability without pretending to know metrics that were not captured.

#### Infer measurements from the runtime plan or command intent

- Benefits: no execution cost.
- Costs or risks: fabricated evidence and false acceptance results.
- Disposition: rejected.
- Reason: Only actual emitted records and process timing are labeled measured.

### Decision

**Selected:** explicitly authorized sandbox executor with measured-output protocol<br>
**Rationale:** Execution requires both contract authorizations and the caller
flag. The executor captures process status, wall-clock duration, and
`ATA_MEASUREMENT_JSON:` records; it evaluates criteria conservatively and
preserves billing quantities without calculating provider charges.

### Assumptions and uncertainty

- Assumption: A caller can provide an isolated working directory and a command
  that emits metrics using the documented protocol.
- Uncertainty: Provider-specific telemetry, distributed tracing, and billing
  exports require future adapters and are not synthesized by this executor.

### Outcome

**Resulting action:** Added `execute_runtime_validation.py`, runtime execution
input/report schemas, orchestrator integration, documentation, and sandbox
fixture tests.<br>
**Observed result:** An authorized local probe produced three measured metrics
and a passed acceptance summary; unauthorized or non-explicit execution
produced blocked/not-executed reports without starting commands.

### Validation evidence

- [measured] `python -m unittest discover -s tests -p 'test_*.py'` — 67 tests passed.
- [measured] `tests/test_runtime_executor.py` — sandbox command executed with `shell=False`, three measured metric records captured, acceptance criteria evaluated, billing quantity preserved separately, and report/input contracts validated.
- [measured] `tests/test_analysis_orchestrator.py` — explicit authorized runtime execution integrated into the full pipeline and output envelope.
- [observed] `git diff --check` — no whitespace errors.

### Traceability

**Source references:** runtime plan schema/helper, `execute_runtime_validation.py`, `tests/test_runtime_executor.py`, `tests/test_analysis_orchestrator.py`<br>
**Affected artifacts:** runtime execution input/report schemas, executor, orchestrator, README, Skill guide, roadmap, input/output contract, changelog<br>
**Supersedes:** none<br>
**Superseded by:** none

---
