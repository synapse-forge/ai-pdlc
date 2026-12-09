# Risk scoring matrix

Risk class = likelihood × consequence, read off this 3×3 matrix.

**Likelihood** — chance the work produces a wrong or harmful outcome:

- `low` — routine, well-understood, deterministic result.
- `medium` — some novelty or uncertainty; ordinary agent-error rate.
- `high` — first-of-kind model, tool, skill, or pattern; known error-prone surface.

**Consequence** — how much harm the outcome can cause:

- `low` — cosmetic: copy, formatting, non-critical UI text; no behavior, data, or security change.
- `medium` — functional: application behavior, CRUD, tests, internal tools; contained blast radius, standard rollback.
- `high` — core/integrity: schema changes, auth, payments, migrations; wide or irreversible blast radius.

| likelihood ↓ / consequence → | low | medium | high |
| ---------------------------- | --- | ------ | ---- |
| low                          | R0  | R1     | R2   |
| medium                       | R0  | R1     | R2   |
| high                         | R1  | R2     | R3   |

**Overrides**

- Critical consequence — secrets, PII, compliance, infra, rollback, or production auth — is forced **R3** in every cell, whatever the likelihood.
- When likelihood **or** consequence is uncertain, use the higher class. Agents may only raise a class; humans lower one.

See [`../risk-model.md`](../risk-model.md) for class meaning, gates, and rules.