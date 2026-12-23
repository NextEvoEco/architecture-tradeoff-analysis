# Skill Scripts

The Phase 1 script provides deterministic normalization for the versioned
Markdown questionnaire and a Markdown answer file. It preserves canonical
question order, source line references, original answers, explicit statuses,
unknowns, and clarification items.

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

The script currently accepts file-based answers. Conversation capture,
semantic answer interpretation, full JSON Schema instance validation, the
recommendation engine, and runtime validation remain deferred.
