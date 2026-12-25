# Skill Scripts

The repository contains deterministic Phase 1 and bounded Phase 2 helpers.
They preserve source references and do not modify an analyzed repository or
claim runtime measurements.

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

Conversation capture, semantic answer interpretation, full JSON Schema instance
validation, code assessment, resource calculation, simulation,
benchmark execution, and runtime validation remain deferred.
