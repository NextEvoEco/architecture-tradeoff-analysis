# Architecture Classification Model

## Purpose

ATA classifies architecture as a composition of independent dimensions. A system may be a modular monolith deployed in containers, using asynchronous messaging and externalized state. “Container” and “modular monolith” describe different dimensions and are not competing labels.

## Dimensions

| Dimension ID                | Dimension                                       | Example values                                                        | Typical evidence                                         |
| --------------------------- | ----------------------------------------------- | --------------------------------------------------------------------- | -------------------------------------------------------- |
| `application_architecture`  | Application structure and service decomposition | Monolithic, Modular Monolith, Microservices, SOA                      | Modules, packages, process boundaries, service manifests |
| `interaction_model`         | How components communicate                      | Synchronous, Asynchronous, Event-driven, Message-driven               | Call sites, queues, brokers, event handlers, protocols   |
| `execution_model`           | How work is scheduled and retained              | Persistent, On-demand, Scheduled, Batch                               | Entrypoints, workers, schedulers, job definitions        |
| `deployment_model`          | Compute packaging and placement                 | Bare Metal, VM, Container, FaaS                                       | Dockerfiles, manifests, launch scripts, IaC              |
| `infrastructure_management` | Who operates the runtime substrate              | Self-managed, Managed, Serverless                                     | Platform configuration, provider resources, runbooks     |
| `deployment_topology`       | Physical/logical distribution                   | Centralized, Distributed, Edge, Hybrid                                | Regions, zones, routing, edge configuration              |
| `state_management`          | Where process and business state lives          | Stateful, Stateless, Externalized State                               | Storage clients, volumes, caches, session handling       |
| `scaling_model`             | How capacity changes                            | Fixed Capacity, Vertical Scaling, Horizontal Scaling, Elastic Scaling | Autoscaling policies, replicas, quotas, capacity config  |

## Architecture Configuration

An Architecture Configuration is the comparison unit:

```yaml
configuration_id: BASELINE-001
name: Current production configuration
dimensions:
  application_architecture: modular_monolith
  interaction_model: synchronous
  execution_model: persistent
  deployment_model: container
  infrastructure_management: managed
  deployment_topology: centralized
  state_management: externalized_state
  scaling_model: horizontal_scaling
evidence_refs: [SRC-001, CFG-004]
status: observed
```

Each dimension value must have a source reference and an evidence class. Use `unknown` when evidence is insufficient. A configuration may contain more than one value for a dimension when the system has materially different deployment units; explain the boundary rather than forcing a single value.

## Classification rules

1. Classify only what the evidence supports; distinguish a declared deployment target from a running deployment.
2. Use the narrowest defensible value and record ambiguity when multiple values remain plausible.
3. Do not infer microservices merely from multiple modules or repositories; identify independently deployable service boundaries.
4. Do not infer serverless from a managed service or an on-demand API; identify the execution/deployment evidence.
5. Do not treat a style as universally superior. Applicability depends on the system, workload, constraints, and target quality attributes.
6. Experimental configurations must be marked `hypothesis` and must include validation criteria.

## Confidence

Confidence is a justification, not a substitute for evidence. A high-confidence classification has direct, unambiguous evidence across the relevant source/configuration boundary. A low-confidence classification has incomplete, conflicting, or indirect evidence and must name the missing check.
