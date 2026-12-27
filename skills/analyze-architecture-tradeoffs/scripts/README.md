# Skill Scripts

The repository contains deterministic Phase 1 through Phase 11 helpers and a
dependency-free JSON contract validator.
They preserve source references and do not modify an analyzed repository or
claim runtime measurements.

## Run the deterministic analysis pipeline

The orchestrator composes questionnaire normalization, recommendation,
decision gating, source inventory, static assessment, optional resource
modeling/simulation, runtime-plan generation, research-extension generation,
contract validation, and JSON artifact output:

```powershell
python skills/analyze-architecture-tradeoffs/scripts/run_architecture_analysis.py `
  --input examples/minimal-requirements-only/input-manifest.json `
  --output analysis-output.json
```

The manifest and every stage artifact are validated before the output envelope
is written. A requirements-only run stops at the Human decision gate. To open
later static stages, supply `accepted_architecture_decision.path` or an inline
recorded decision. Optional evidence entries can use `resource_model_input`,
`simulation_input`, `runtime_validation_input`, or
`research_extension_input`; their paths are resolved relative to the manifest.
The orchestrator writes only to the output location and never executes the
analyzed repository.

## Generate provider-neutral reports

Project an analysis envelope into Markdown, CSV, and a validated report
manifest:

```powershell
python skills/analyze-architecture-tradeoffs/scripts/generate_analysis_report.py `
  --input analysis-output.json `
  --output-dir analysis-report
```

The generator produces `analysis-summary.md`, `architecture-options.md`,
`evidence-register.md`, `findings.csv`, `architecture-options.csv`, and
`report-manifest.json`. When a runtime report exists it also produces
`runtime-metrics.csv`. These are deterministic projections of the source JSON;
they preserve evidence classes and limitations and do not add scores, ranks,
semantic interpretations, or provider claims.

## Normalize an answer file

From the repository root:

```powershell
python skills/analyze-architecture-tradeoffs/scripts/normalize_architecture_drivers.py `
  --questionnaire questionnaires/nfr-core-v1.md `
  --answers examples/minimal-requirements-only/answers.md `
  --output examples/minimal-requirements-only/architecture-drivers.json
```

The output is a normalized `architecture-drivers` object. Missing answers are
represented as `unknown`; answers marked `needs_clarification` produce stable
clarification IDs. The script does not interpret prose semantically and does
not invent workload, cost, capacity, or runtime values.

## Capture a canonical questionnaire session

Capture the same question bank as a traceable session. File input uses the
existing normalizer for the nested `normalized_drivers` artifact; conversation
input accepts a caller-provided answer map or the interactive CLI. Both modes
preserve question IDs, canonical wording, original text, normalized values,
source references, ambiguity, and clarification history:

```powershell
python skills/analyze-architecture-tradeoffs/scripts/capture_questionnaire_session.py `
  --questionnaire questionnaires/nfr-core-v1.md `
  --answers examples/minimal-requirements-only/answers.md `
  --session-id QSESSION-review-001 `
  --output questionnaire-session.json
```

Use `--interactive` instead of `--answers` to ask the canonical questions on
stdin. Choice questions accept only a leading `yes`, `no`, or `unknown` token;
unrecognized choices become `needs_clarification`. Free text is whitespace
normalized only. The session contract is
`schemas/questionnaire-session.schema.json`. No question, semantic
requirement, workload, price, or runtime fact is invented.

## Generate architecture options

Use the normalized drivers as input to the Phase 2 deterministic option
generator:

```powershell
python skills/analyze-architecture-tradeoffs/scripts/recommend_architecture_options.py `
  --drivers examples/minimal-requirements-only/architecture-drivers.json `
  --requested modular_monolith containerized_services event_driven_serverless hybrid `
  --output examples/minimal-requirements-only/architecture-options.json
```

Each option composes independent architecture dimensions and includes
requirements claims, benefits, costs, risks, assumptions, decision conditions,
and validation needs. The generator does not assign a score, rank options, or
create an accepted Human decision. Unsupported requested candidates are
explicitly excluded rather than invented.

## Record a Human architecture decision

Record a decision against the recommendation artifact without changing the
recommendation or an analyzed repository:

```powershell
python skills/analyze-architecture-tradeoffs/scripts/record_architecture_decision.py `
  --recommendation examples/minimal-requirements-only/architecture-options.json `
  --decision examples/minimal-requirements-only/architecture-decision-input.json `
  --output examples/minimal-requirements-only/architecture-decision.json
```

The recorder verifies that the selected configuration exists in the
recommendation. An `accepted` decision copies that configuration into the
target; a `modified` decision must supply an explicit `target_configuration`.
Only those two states open the decision gate for later code assessment or
runtime-validation planning. Runtime execution still requires separate
authorization and evidence. `proposed`, `rejected`, and `deferred` decisions
remain blocked.

## Discover a source inventory

Create a deterministic, read-only inventory for a supplied repository:

```powershell
python skills/analyze-architecture-tradeoffs/scripts/discover_source_inventory.py `
  --repository tests/fixtures/source-discovery `
  --revision fixture-rev-001 `
  --output tests/fixtures/source-discovery-inventory.json
```

The output records stable file IDs, relative paths, file metadata and hashes,
supported declared dependencies, configuration artifacts, source references,
and explicit exclusions. Sensitive filenames and common generated/VCS
directories are excluded without reading their contents. The helper does not
execute source code, infer a complete architecture classification, or modify
the supplied repository. Omit `--revision` when the revision is unavailable;
the output then marks it as `unknown` rather than inventing one.

## Classify static architecture signals

Create a source-only L1 classification without requiring a Human target
decision:

```powershell
python skills/analyze-architecture-tradeoffs/scripts/classify_source_architecture.py `
  --repository tests/fixtures/source-discovery `
  --revision fixture-rev-001 `
  --output architecture-classification.json
```

The hook reuses the bounded provider-neutral marker rules used by code
assessment and emits `architecture-classification.schema.json`. It covers the
eight independent dimensions and records line-level source references where
available. A detected value is `inferred`; no supported marker is `unknown`.
It never claims complete semantic parsing or runtime behavior.

## Validate a generated contract instance

Validate any JSON artifact against a repository schema, including local file
references and the bounded conditional and alternative rules used by ATA
schemas:

```powershell
python skills/analyze-architecture-tradeoffs/scripts/validate_contract.py `
  --schema schemas/architecture-recommendation.schema.json `
  --instance examples/minimal-requirements-only/architecture-options.json
```

Use `--json` for stable machine-readable diagnostics. The validator has no
third-party dependency and reports the instance path, schema path, and reason
for every issue. It validates the contract vocabulary used in this repository;
it is not a claim of full JSON Schema draft implementation.

Provider/LLM semantic answer interpretation beyond the controlled boundary and
provider pricing remain deferred.

## Assess code architecture against an accepted target

Run the bounded, read-only L1 assessment only after a Human decision recorder
has produced an `accepted` or `modified` target:

```powershell
python skills/analyze-architecture-tradeoffs/scripts/assess_code_architecture.py `
  --repository tests/fixtures/source-discovery `
  --decision examples/minimal-requirements-only/architecture-decision.json `
  --revision fixture-rev-001 `
  --output code-assessment.json
```

The helper creates deterministic marker-based classifications for the eight
architecture dimensions, a component/deployment inventory, and findings with
`implemented`, `partially_implemented`, `missing`, `conflicting`, or `unknown`
states. Every finding links to source references and the accepted target's
evidence references. The marker rules are intentionally bounded and do not
claim complete semantic parsing, runtime behavior, measurements, capacity,
cost, or benchmark results. A proposed, rejected, or deferred decision is
blocked before the repository is read.

## Build an L2 resource model

Provide explicit resource observations and workload scenarios to the
deterministic resource model:

```powershell
python skills/analyze-architecture-tradeoffs/scripts/model_resource_efficiency.py `
  --input tests/fixtures/resource-model/input.json `
  --output resource-model.json
```

The helper converts only supported units, preserves `allocation`, `usage`,
and `billing` layers, records formulas and input references, composes supplied
cost terms, and normalizes sensitivity ranges. Missing duration, workload, or
cost inputs remain explicit limitations. It does not invent prices, workload
values, capacity, provider billing rules, or measured results.

## Compare alternative architectures and trade-offs

Compare the bounded recommendation catalog against a selected baseline:

```powershell
python skills/analyze-architecture-tradeoffs/scripts/compare_architecture_tradeoffs.py `
  --recommendation examples/minimal-requirements-only/architecture-options.json `
  --baseline-id modular_monolith `
  --output architecture-tradeoff-report.json
```

The report compares independent dimensions and preserves benefits, costs,
risks, migration implications, operational implications, validation needs, and
explicit exclusions. It never creates a rank, score, universal winner, or
accepted architecture decision. A Human decision remains a separate required
state in the report.

## Run a declared L3 simulation

Run the supported deterministic queue model only with explicit parameters and
assumptions:

```powershell
python skills/analyze-architecture-tradeoffs/scripts/simulate_workload.py `
  --input tests/fixtures/simulation/input.json `
  --output simulation.json
```

The output publishes model ID/version, assumptions, normalized parameters,
trace, and metrics labeled `simulated`. It is reproducible for the same input
and never claims a measurement, benchmark pass, production capacity, or
availability result.

## Build an L4 runtime-validation plan

Create a validation plan only after a Human decision artifact has opened the
runtime-validation gate:

```powershell
python skills/analyze-architecture-tradeoffs/scripts/plan_runtime_validation.py `
  --input tests/fixtures/runtime-validation/input.json `
  --output runtime-validation-plan.json
```

The helper requires an accepted or modified target, a declared isolated
environment and revision, comparable functionality/workload/service-quality
controls, explicit metrics, acceptance criteria, source references, and
reproducible instructions. It emits planned checks with unknown evidence
status. It does not start a target, collect measurements, modify an
environment, or report a benchmark as passed. Explicit execution authorization
is preserved as `authorized_not_executed` until the execution contract and
explicit caller permission are supplied.

## Execute an authorized validation plan

The executor runs only explicit argv commands in a declared sandbox. It
requires the plan's execution authorization, an execution-input authorization,
and the CLI `--execute` flag:

```powershell
python skills/analyze-architecture-tradeoffs/scripts/execute_runtime_validation.py `
  --plan runtime-validation-plan.json `
  --input runtime-execution-input.json `
  --execute `
  --output runtime-validation-report.json
```

Commands must emit measurements explicitly using lines prefixed with
`ATA_MEASUREMENT_JSON:` and a JSON object containing `metric_id`, `value`, and
`unit`. The report labels those values `measured`, records wall-clock duration
and process status, evaluates declared acceptance criteria, and keeps supplied
billing quantities in a separate `quantity_class: billing` layer. It uses
`shell=False`, captures bounded output, rejects working directories outside
the sandbox, and never modifies the analyzed repository. Without `--execute`
it returns `not_executed` without starting a command. The input and output
contracts are `runtime-execution-input.schema.json` and
`runtime-validation-report.schema.json`.

## Propose deferred research extensions

Transform explicitly unresolved `unknown` or `conflicting` findings into a
reviewable research backlog:

```powershell
python skills/analyze-architecture-tradeoffs/scripts/propose_research_extensions.py `
  --input tests/fixtures/research-extensions/input.json `
  --output research-extension.json
```

The helper preserves supplied phenomena, research questions, hypotheses,
candidate explanations, variables, controls, metrics, and source references.
Every proposal is `deferred` with `unknown` evidence, requires separate
authorization for any experiment, and explicitly disallows prototype
execution, autonomous architecture decisions, empirical claims, and
generalization. It does not infer a root cause or select an architecture.

## Execute an authorized research replication

Run one declared argv protocol repeatedly in a sandbox only when the research
execution input carries explicit authorization and the caller supplies
`--execute`:

```powershell
python skills/analyze-architecture-tradeoffs/scripts/execute_research_protocol.py `
  --input research-execution-input.json `
  --execute `
  --output research-execution-report.json
```

The executor captures only process status, wall-clock duration, and explicit
`ATA_MEASUREMENT_JSON:` observations. It preserves replication controls and
measured evidence but hard-codes the boundary that root cause is not
established, architecture acceptance is not allowed, and generalization is not
attempted. It never modifies the analyzed repository.

## Audit the local product contracts

Run the final local audit for required scripts, Python syntax, JSON schemas,
local schema references, and required documentation:

```powershell
python skills/analyze-architecture-tradeoffs/scripts/audit_ata_product.py `
  --repository . `
  --output product-audit-report.json
```

The audit is a packaging and contract check; it does not replace the full test
suite or validate an external provider or target environment.
