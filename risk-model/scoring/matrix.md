# Risk scoring matrix

Read the minimum risk class from this 3×3 matrix after selecting the axes. Classification order, evidence and reclassification authority follow [Scoring](../risk-model.md#scoring).

**Likelihood** — chance the work produces a wrong or harmful outcome:

- `high` — a first-of-kind model, tool, skill or pattern for the project, or documented failures on the affected path relevant to this operation.
- `low` — an established procedure with retained successful verification for comparable scope, inputs and dependencies, with no applicable high-likelihood condition.
- `medium` — the operation is within an established procedure, but the available evidence does not establish the low category; no high-likelihood condition applies. An unestablished procedure is first-of-kind and therefore high.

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

- Critical consequence, as defined in the [risk model](../risk-model.md#consequence-vs-likelihood), is forced **R3** in every cell, whatever the likelihood. Classify the requested operation and its authorized downstream use, not the document's topic alone.
- Apply the highest matching consequence category. For an uncertain axis use the highest category not excluded by evidence, defaulting to `high` when no category can be excluded. If critical exposure is unknown, stop the affected action for clarification; a high axis does not replace the critical-consequence decision.

See [`../risk-model.md`](../risk-model.md) for class meaning, gates, and rules.
