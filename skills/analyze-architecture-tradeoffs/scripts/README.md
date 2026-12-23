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

Conversation capture, semantic answer interpretation, full JSON Schema instance
validation, source discovery, code assessment, resource calculation, simulation,
benchmark execution, and runtime validation remain deferred.
