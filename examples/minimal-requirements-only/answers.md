# Minimal Requirements-only Answer File

Questionnaire ID: `nfr-core`
Questionnaire version: `1.0.0`
Answer source: `file`

## NFR-PERF-001

Original answer:
The API should return normal requests within 500 ms at p95 for 50 concurrent users. The exact peak throughput is unknown.

Status: `answered`

## NFR-SCALE-001

Original answer:
Yes. The expected peak is 500 concurrent requests, and scale-out should complete within 60 seconds. Burst duration is unknown.

Status: `answered`

## NFR-INTEGRATION-001

Original answer:
Yes. The system integrates with an external order system through an API. Retry and idempotency rules still need confirmation.

Status: `needs_clarification`

## NFR-AVAIL-001

Original answer:
The service should recover after a dependency failure, but no availability, RTO, or RPO target has been approved.

Status: `unknown`

## NFR-DATA-001

Original answer:
Order state is owned by the order system. Local read models may be eventually consistent.

Status: `answered`

## NFR-SEC-001

Original answer:
Authentication is required. Data residency and audit retention are not yet confirmed.

Status: `needs_clarification`

## NFR-OPS-001

Original answer:
The team wants independent deployment for the API and asynchronous order processing. Observability requirements are not yet specified.

Status: `needs_clarification`

## NFR-COST-001

Original answer:
Compare architecture cost per 10,000 requests. Provider, egress, and operations cost terms have not been selected.

Status: `needs_clarification`
