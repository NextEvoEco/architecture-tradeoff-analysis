# Resource Efficiency Analysis Model

## Measurement layers

| Layer      | Meaning                            | Example                 | Allowed claim                    |
| ---------- | ---------------------------------- | ----------------------- | -------------------------------- |
| Allocation | Capacity configured or reserved    | 4 vCPU, 16 GiB memory   | “Configured capacity is …”       |
| Usage      | Resource consumed during execution | 35% CPU over 10 minutes | “Observed/measured usage is …”   |
| Billing    | Provider/accounting quantity       | 0.67 vCPU-hours billed  | “Reported billing quantity is …” |

These layers must never be silently substituted for one another.

## Core quantities and units

| Quantity               | Canonical unit           | Minimum inputs                              |
| ---------------------- | ------------------------ | ------------------------------------------- |
| CPU consumption        | CPU-hours                | CPU used or allocated, duration             |
| Memory consumption     | GiB-hours                | Memory used or allocated, duration          |
| GPU consumption        | GPU-hours                | GPU count/fraction, duration                |
| Storage                | GiB-months               | Capacity, retention period                  |
| Network transfer       | GiB                      | Bytes transferred and direction             |
| Execution count        | executions               | Event/request count                         |
| Execution duration     | seconds                  | Start/end or duration distribution          |
| Resource utilization   | ratio or percent         | Usage and comparable capacity               |
| Idle resource ratio    | ratio or percent         | Idle period and allocation/usage definition |
| Throughput             | workload units/second    | Completed units and elapsed time            |
| Latency                | milliseconds/seconds     | Request timestamps or measured distribution |
| Scaling overhead       | resource/time/cost delta | Before/after scaling behavior               |
| Cost per workload unit | currency/unit            | Cost basis and workload count               |
| Break-even point       | workload units or time   | Fixed and variable cost terms               |

## Formula conventions

Use explicit formulas and preserve precision until the final presentation step.

```text
CPU-hours = CPU capacity (vCPU) × active duration (hours)
Memory GiB-hours = memory capacity (GiB) × active duration (hours)
Utilization ratio = measured usage ÷ comparable capacity
Idle ratio = idle resource quantity ÷ allocated resource quantity
Cost per unit = total comparable cost ÷ completed workload units
Break-even workload = fixed cost difference ÷ variable cost difference per unit
```

These are model formulas, not universal billing formulas. Provider billing rules, reserved capacity, minimum durations, egress, storage operations, API calls, LLM tokens, database capacity, and operational labor may add terms. The report must state which terms are included and excluded.

## Scenario model

Each scenario should identify:

- `scenario_id`, workload class, and purpose;
- arrival/concurrency or execution-count assumptions;
- duration and time horizon;
- resource inputs and units;
- quality constraints such as latency or availability;
- evidence references for each parameter;
- calculation method and output precision;
- uncertainty and validation requirement.

Use ranges or sensitivity analysis when point estimates would imply false precision. Do not invent prices or workload values.

## Comparison rules

1. Compare the baseline and alternatives over the same workload and functional scope.
2. Separate fixed, variable, migration, operational, and failure-recovery costs.
3. Include initialization, idle, scaling, data transfer, downstream, database, external API, and LLM costs when material and supported.
4. Show resource efficiency alongside engineering and operational trade-offs.
5. Report break-even conditions, not just one expected cost.
6. Flag calculated or simulated outcomes as unmeasured until benchmark evidence exists.
