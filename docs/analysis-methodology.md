# Analysis Methodology

## Workflow

### Phase 1 — System Discovery

Inventory the repository and available artifacts. Identify the system boundary, components, service boundaries, entry points, execution paths, dependency graph, data flow, control flow, external services, and deployment units. Record source references and unknowns.

### Phase 2 — Resource Characterization

For each relevant component, describe CPU, memory, GPU, storage, disk I/O, network I/O, database connections, external API calls, LLM/token use, process lifetime, initialization, duration, concurrency, idle allocation, and state persistence. Keep allocation, usage, and billing quantities separate.

### Phase 3 — Baseline Architecture Modeling

Create the observed or inferred Architecture Configuration for the current system. Add component profiles, resource allocation, lifecycle, workload assumptions, scaling behavior, performance constraints, infrastructure dependencies, known bottlenecks, and unknown information.

### Phase 4 — Alternative Architecture Modeling

Generate only alternatives that address a visible constraint or opportunity. Consider monolithic, modular monolith, microservices, container-based deployment, serverless, hybrid, and experimental configurations where applicable. Record excluded options and reasons. Mark experimental designs as hypotheses.

### Phase 5 — Workload Scenario Modeling

Define relevant idle, low, normal, peak, bursty, sustained-high, concurrent, long-running, and failure/recovery scenarios. For every parameter, record a source or explicit assumption, unit, range, and whether it is configured, estimated, simulated, or measured.

### Phase 6 — Resource Efficiency Analysis

Apply deterministic formulas to supported scenarios. Preserve inputs, units, formulas, conversion factors, output precision, and uncertainty. Calculate utilization, idle ratio, throughput, latency, scaling overhead, cost per workload unit, and break-even points only when the inputs justify them.

### Phase 7 — Architecture Trade-off Analysis

Compare configurations across resource efficiency, performance, scalability, cost, operational and implementation complexity, migration cost, reliability, availability, maintainability, observability, security, vendor lock-in, and failure isolation. Present dimension-level trade-offs and decision conditions; do not generate a universal weighted ranking.

### Phase 8 — Validation and Benchmark Planning

For claims not established by static analysis or deterministic modeling, specify validation requirements, benchmark scenarios, metrics, environment, expected results, acceptance criteria, and reproducible execution instructions. Comparable functionality, workload, and service-quality constraints are mandatory.

### Phase 9 — Report Generation

Generate the applicable Markdown artifacts and optional JSON/CSV data. Include an analysis summary, maturity level, decision conditions, evidence register, assumptions, limitations, and next validation steps.

## Responsibility boundaries

| Responsibility                                 | AI-assisted analysis        | Deterministic tooling | Human reviewer               |
| ---------------------------------------------- | --------------------------- | --------------------- | ---------------------------- |
| Semantic discovery and architecture hypothesis | Primary                     | Support               | Confirm important boundaries |
| Formula calculation and unit conversion        | Explain inputs/formulas     | Primary               | Review assumptions           |
| Schema and consistency validation              | Interpret errors            | Primary               | Resolve policy questions     |
| Workload/business constraints                  | Elicit and document         | Validate shape        | Supply or approve            |
| Benchmark execution                            | Plan only unless authorized | Execute reproducibly  | Authorize and assess         |
| Final architecture decision                    | Provide trade-offs          | Provide evidence      | Own the decision             |

## Analysis limits

Source-only analysis can identify structure and likely resource drivers but cannot establish runtime utilization, tail latency, actual cost, failure frequency, or service capacity without runtime evidence. The report must state these limits rather than fill them with generic defaults.
