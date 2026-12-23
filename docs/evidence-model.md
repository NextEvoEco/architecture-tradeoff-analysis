# Evidence and Traceability Model

## Evidence classes

| Class        | Meaning                                                             | Example                                                             |
| ------------ | ------------------------------------------------------------------- | ------------------------------------------------------------------- |
| `observed`   | Directly present in source, configuration, or supplied record       | A worker process is declared in `worker.py`                         |
| `inferred`   | Reasoned from observed evidence                                     | A call path is likely synchronous because it blocks on the response |
| `assumed`    | Set for modeling because evidence is missing                        | Normal load is assumed to be 100 requests/second                    |
| `calculated` | Produced by an explicit deterministic formula                       | 20 vCPU-hours from capacity and duration                            |
| `simulated`  | Produced by a declared simulation model                             | Queue depth under a burst scenario                                  |
| `measured`   | Obtained from actual execution/monitoring or a supplied measurement | p95 latency from a benchmark run                                    |
| `unknown`    | Not currently determinable                                          | Actual idle CPU is unavailable from source code                     |

## Finding contract

Every material finding must include:

- `finding_id` and `component_id`;
- `architecture_configuration`;
- `evidence_class`;
- `source_references`;
- `analysis_method`;
- `assumptions`;
- `result`;
- `confidence_justification`;
- `limitations`;
- `required_validation`.

The JSON shape is defined in `schemas/finding.schema.json`.

## Source references

Prefer references with:

- repository path;
- symbol, section, or resource identifier;
- one-based line range when available;
- repository revision or content hash;
- source kind and a short locator description.

For supplied runtime records or external documentation, record the origin, timestamp/version, and retrieval context when available. Do not copy secrets or unnecessary sensitive content into evidence artifacts.

## Architecture-driver answer provenance

Each normalized answer must preserve:

- canonical question ID and questionnaire version;
- original answer text;
- normalized value, unit, and range when available;
- answer source: conversation, file, supplied document, inference, or Human review;
- answer status, ambiguity, confidence, and clarification references;
- source references and session/revision metadata when available.

An answer supplied by a user is not automatically a measurement. If the answer reports a target or expectation, retain that provenance in the session narrative and use the applicable ATA evidence class for the normalized claim. If the answer lacks confirmation, preserve it as an assumption or unknown rather than adding precision.

## Architecture recommendation and decision provenance

Keep these states separate:

1. `recommendation` — AI-generated candidate configurations and trade-offs;
2. `decision` — Human acceptance, modification, rejection, or deferral;
3. `code_assessment` — source-based comparison with the accepted target;
4. `runtime_validation` — authorized checks and actual results.

A recommendation may inform a decision, but it is not a decision. A code assessment may identify implementation gaps, but it is not runtime validation. Each state should link to the preceding artifact and retain the decision status and unresolved uncertainty.

## Traceability rules

1. A conclusion must link to one or more findings, assumptions, calculations, simulations, or measurements.
2. A calculation must link to its inputs and formula.
3. A trade-off must link to the configurations it compares and the affected findings.
4. A recommendation or decision condition must state the evidence and uncertainty that could change it.
5. A validation claim must link to an executed check or supplied result.
6. An unresolved unknown must remain visible in the summary and benchmark plan.
7. A code-assessment or runtime-validation result must identify the accepted target decision it evaluates.

## Confidence and limitations

Confidence explains why the evidence supports the result; it is not a probability unless a probability model is explicitly defined. The report must state what could invalidate the finding, what is not observed, and what validation is required.

## Prohibited evidence behavior

The Skill must not fabricate resource data, convert configuration into measured usage, describe static inference as measurement, claim serverless always saves cost, claim microservices always scale better, omit migration or downstream limits, or report an unexecuted benchmark as passed.
