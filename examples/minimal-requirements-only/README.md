# Minimal Requirements-only Example

This fixture demonstrates the first stage of the requirements-driven workflow without a source repository.

Use `input-manifest.json` with `answers.md` and the versioned [`nfr-core` questionnaire](../../questionnaires/nfr-core-v1.md). A valid result may normalize the architecture drivers and produce architecture options, but it must mark current-code conformity, runtime utilization, actual cost, latency measurements, and capacity as unknown.

The example intentionally includes unanswered and ambiguous requirements. The Skill should preserve these as clarification items or `unknown` values rather than inventing targets.

Generate the normalized architecture-driver artifact from the repository root:

```powershell
python skills/analyze-architecture-tradeoffs/scripts/normalize_architecture_drivers.py `
  --questionnaire questionnaires/nfr-core-v1.md `
  --answers examples/minimal-requirements-only/answers.md `
  --output examples/minimal-requirements-only/architecture-drivers.json
```

The checked-in `architecture-drivers.json` is the expected deterministic output
for this fixture.

Generate the bounded architecture recommendation package:

```powershell
python skills/analyze-architecture-tradeoffs/scripts/recommend_architecture_options.py `
  --drivers examples/minimal-requirements-only/architecture-drivers.json `
  --requested modular_monolith containerized_services event_driven_serverless hybrid `
  --output examples/minimal-requirements-only/architecture-options.json
```

The checked-in `architecture-options.json` remains a conditional decision-
support package. It does not rank options or record an accepted architecture.
