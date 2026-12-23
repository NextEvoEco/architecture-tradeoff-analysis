# Core Architecture Drivers Questionnaire

Questionnaire ID: `nfr-core`
Questionnaire version: `1.0.0`
Language: English
Status: Fixture

This questionnaire captures architecture drivers for an initial architecture recommendation. It is not a runtime benchmark and does not replace domain-specific follow-up questions.

## NFR-PERF-001

Category: performance

Question:
What response-time or throughput targets must the system meet for its important user or system interactions?

Purpose:
Capture measurable performance goals instead of the unqualified statement "high performance."

Answer type:
Free text with target, percentile, workload, and unit.

Required follow-up:
- Which interaction or operation does the target apply to?
- Is the target p50, p95, p99, maximum, or average?
- What throughput or concurrency should be present when the target is evaluated?

Output fields:
- `performance_targets`
- `latency_percentile`
- `throughput_target`
- `concurrency_target`

Completion condition:
The answer contains an operation, a measurable target, and a workload context, or is explicitly recorded as `unknown`.

## NFR-SCALE-001

Category: scalability

Question:
Does the system need to scale out automatically when workload increases?

Purpose:
Determine whether elastic scaling is an architecture driver.

Answer type:
Choice: `yes` / `no` / `unknown`

Required follow-up when the answer is `yes`:
- Expected peak concurrency or request rate.
- Acceptable scale-out time.
- Expected burst duration and sustained-load duration.
- Maximum acceptable latency while scaling.

Output fields:
- `elastic_scaling_required`
- `peak_concurrency`
- `peak_request_rate`
- `scale_out_time`
- `burst_duration`

Completion condition:
The answer has a choice and, when applicable, at least one workload boundary or is explicitly recorded as `unknown`.

## NFR-INTEGRATION-001

Category: integration

Question:
Must the system integrate with other systems or external services?

Purpose:
Identify integration boundaries, contracts, and coupling constraints.

Answer type:
Choice: `yes` / `no` / `unknown` plus a system list.

Required follow-up when the answer is `yes`:
- Which systems are involved and who owns each data set?
- Are interactions synchronous, asynchronous, event-driven, or mixed?
- What authentication, retry, timeout, idempotency, and compatibility rules apply?

Output fields:
- `integration_required`
- `integration_systems`
- `interaction_models`
- `integration_contracts`
- `failure_handling_requirements`

Completion condition:
Each named integration has an owner, interaction model, and contract or an explicit unknown marker.

## NFR-AVAIL-001

Category: availability and recovery

Question:
What availability and recovery outcomes are required when a component or dependency fails?

Purpose:
Capture reliability, availability, recovery-time, and recovery-point drivers.

Answer type:
Free text with target values where applicable.

Required follow-up:
- Required availability or service-level objective.
- Recovery time objective (RTO).
- Recovery point objective (RPO).
- Which failures must be isolated, retried, degraded, or manually recovered?

Output fields:
- `availability_target`
- `rto`
- `rpo`
- `failure_isolation_requirements`
- `degradation_requirements`

Completion condition:
The answer identifies the critical failure outcomes or is explicitly recorded as `unknown`.

## NFR-DATA-001

Category: data and state

Question:
What consistency, state ownership, retention, and data-loss rules must the architecture preserve?

Purpose:
Determine state-management and data-boundary constraints.

Answer type:
Free text with choices where useful: strong consistency, eventual consistency, session state, immutable history, or unknown.

Required follow-up:
- Which operations require atomicity or strong consistency?
- Which data owner is authoritative?
- What retention, deletion, and migration rules apply?
- Is temporary data loss acceptable for any data class?

Output fields:
- `consistency_requirements`
- `state_ownership`
- `retention_requirements`
- `migration_requirements`
- `data_loss_tolerance`

Completion condition:
The answer names the critical data classes and their consistency/ownership rules or records them as unknown.

## NFR-SEC-001

Category: security and compliance

Question:
What security, privacy, compliance, audit, or data-residency constraints affect the architecture?

Purpose:
Identify constraints that may exclude otherwise suitable architecture options.

Answer type:
Free text with a list of applicable controls or regulations.

Required follow-up:
- Which data is sensitive or regulated?
- What identity, authorization, audit, encryption, and key-management controls are required?
- Are there data-residency, provider, or network-boundary restrictions?

Output fields:
- `security_requirements`
- `compliance_requirements`
- `audit_requirements`
- `data_residency_constraints`
- `provider_constraints`

Completion condition:
Applicable constraints are named or explicitly recorded as unknown.

## NFR-OPS-001

Category: operations and change

Question:
What operational, deployment, observability, and team constraints must the architecture support?

Purpose:
Capture maintainability, deployability, ownership, and operational complexity drivers.

Answer type:
Free text with priority: `must` / `should` / `could`.

Required follow-up:
- How often must components be released or independently scaled?
- What monitoring, tracing, logging, and audit visibility is required?
- Which teams own the components and what skills or platform constraints exist?

Output fields:
- `deployment_requirements`
- `observability_requirements`
- `ownership_boundaries`
- `team_constraints`
- `change_frequency`

Completion condition:
The answer identifies operational responsibilities and required visibility or records them as unknown.

## NFR-COST-001

Category: cost and sustainability

Question:
What cost, budget, unit-economics, or sustainability boundaries must the architecture respect?

Purpose:
Identify cost drivers without inventing prices or treating a model estimate as a bill.

Answer type:
Free text with currency, period, workload unit, or sustainability target where applicable.

Required follow-up:
- Is there a fixed budget, variable cost limit, or cost-per-transaction target?
- Which workload unit should be used for comparison?
- Are migration, operations, failure, egress, provider, or labor costs material?

Output fields:
- `cost_constraints`
- `cost_unit`
- `budget_period`
- `included_cost_terms`
- `sustainability_constraints`

Completion condition:
The answer identifies the comparison boundary or explicitly records cost constraints as unknown.
