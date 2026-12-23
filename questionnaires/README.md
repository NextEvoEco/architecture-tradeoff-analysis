# Architecture-driver questionnaires

Questionnaires are versioned, human-readable source artifacts for Stage 1 of the ATA workflow.

Rules:

- Preserve stable question IDs and canonical wording.
- Add follow-up questions explicitly rather than generating them silently.
- Record breaking semantic changes as a new questionnaire version.
- Keep user answers in a separate session or answer file.
- Do not treat a questionnaire answer as a runtime measurement unless it cites an actual measurement source.

The current fixture is [`nfr-core-v1.md`](nfr-core-v1.md).
