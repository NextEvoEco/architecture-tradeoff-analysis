# Test Strategy

The test suite will be fixture-driven and will not require mutation of a target repository. Each fixture should have a source/configuration bundle, an input manifest, expected classification assertions, and expected evidence/limitation assertions.

## Required positive fixtures

1. Persistent monolithic application.
2. Modular monolithic application.
3. Microservices application.
4. Containerized application.
5. Event-driven serverless application.
6. Hybrid application.
7. Long-running worker.
8. LLM-based application.

Fixtures must verify that multiple architecture dimensions compose correctly. For example, a modular monolith can be containerized, and a microservice can be persistent or on-demand.

## Required assertions

- classification correctness and ambiguity handling;
- source-reference traceability;
- resource formula and unit-conversion correctness;
- configured/observed/measured/billing separation;
- missing-information and unknown handling;
- assumption transparency;
- alternative applicability and exclusion reasons;
- report/schema consistency;
- reproducibility for deterministic calculations;
- absence of architecture bias and universal rankings.

## Negative cases

- Source code contains no runtime metric, but output claims measured utilization.
- Configuration declares a capacity, but output calls it actual usage.
- A benchmark is planned but output says it passed.
- A requested alternative is inapplicable, but output gives it an unqualified score.
- Required source reference or finding field is missing.
- Workload parameter has neither a source nor an explicit assumption.
- Calculator receives incompatible units or missing required inputs.
- Output includes secrets or unnecessary sensitive source content.

Automated test implementation is deferred to the implementation phase. This file defines the initial acceptance matrix.
