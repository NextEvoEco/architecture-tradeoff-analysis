# Minimal Source-only Example

This example demonstrates the source-only input mode. Place a target repository at `target-system/` and use `input-manifest.json` as the run manifest.

Because this example supplies no runtime metrics, prices, workload profile, or benchmark result, a valid run can support static discovery/classification and clearly labeled estimates only. It must mark actual utilization, latency, cost, and failure behavior as unknown unless those facts are present in the source or supplied evidence.

The example is a contract fixture, not a completed analysis result. A source-only run cannot produce a requirements-driven recommendation with confirmed architecture drivers until a questionnaire answer file or requirements document is supplied.

For the read-only Phase 3 inventory helper, provide the actual repository path
and an observed revision when available:

```powershell
python skills/analyze-architecture-trades/scripts/discover_source_inventory.py `
  --repository examples/minimal-source-only/target-system `
  --revision <supplied-revision> `
  --output examples/minimal-source-only/architecture-inventory.json
```

The helper only discovers metadata and declared dependencies. It does not
execute the target repository or modify it, and it marks an omitted revision as
unknown.
