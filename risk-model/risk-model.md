# Risk model

Every work item is sized by risk before an agent touches it. A likelihood × consequence assessment yields a class (R0–R3); the class sets agent autonomy and the human gates the work must pass. This file is the canonical home for classes, rules, escalation, and the risk register schema.

## Scoring

Class = likelihood × consequence, read off the matrix in [`scoring/matrix.md`](scoring/matrix.md). When either axis is uncertain, use the higher class; agents may only raise, humans lower.

## Classes

| Class | Typical work | Autonomy | Human gates |
| :--- | :--- | :--- | :--- |
| R0 — Cosmetic | copy, formatting, non-critical UI text | Full agent autonomy | Sampled TR audit |
| R1 — Standard | CRUD, tests, internal tooling | Agent works, evidence reviewed | TR at plan and merge; RA at release |
| R2 — Core | schema changes, auth, payments, migrations | Human-in-the-loop planning | PO, TR, RO from spec to merge; RA at release |
| R3 — Critical | secrets, PII, compliance, infra, rollback | Human-led, agent assists | All roles at every stage; security sign-off; RO + RA dual release sign-off |

## Class rules

- Classes attach to **work items**, not projects or teams, and can change mid-flight.
- **Raising** a class is cheap and agent-initiated; **lowering** always requires a human decision.
- **Agent growth is work**: a new skill, tool, or crew is itself a work item and earns its class before it can be installed or reused.

## Forced gate triggers

A human gate opens regardless of class when any of these fire:

- scope, dependency, or blast-radius change (immediate reassessment);
- a first-of-kind model, tool, skill, or pattern (TR at the next boundary);
- a new external dependency (supply-chain review);
- contact with protected data, auth, secrets, or infra (forced R3);
- a production incident on the affected path;
- a change to a reviewed revision, which invalidates the prior decision.

## Consequence vs likelihood

- Consequence sets the floor; likelihood only steps process up, never below the floor.
- Critical consequence (secrets, PII, compliance, infra, rollback, production auth) is forced **R3** in every cell of the matrix.

## Default class

| Work type | Default |
| :--- | :--- |
| copy, formatting, non-critical UI text | R0 |
| CRUD, tests, internal tooling | R1 |
| schema changes, auth, payments, migrations | R2 |
| secrets, PII, compliance, infra, rollback | R3 |

When in doubt, choose the higher default; only a human may lower it.

## R0 sampling

- R0 work runs fully autonomous under a sampled TR audit.
- Promote an R0 item to evidence review when it triggers a forced gate, gains blast radius, or lands under a first-of-kind pattern.

## Escalation

- Every escalation lands on RO (stop-work authority) or RA (operations).
- Asynchronous for R0; immediate for R2 and above; always recorded in the register.
- Drift and non-determinism tolerances are set per project in the register; exceeding a tolerance is an escalation, not a silent pass.

## Tolerances

Tolerances bound acceptable drift and non-determinism per project. Exceeding one escalates (see above). Values live in the risk register (`tolerances`), not here.

## Risk register schema

Single shared register at `workspace/risks/risk-register.yaml`. Every pod reads and writes it; it is updated at every gate and feeds retrospectives.

```yaml
version: 0.1.0
product: <product>
tolerances:
  drift: <max allowed spec-to-product divergence>
  non_determinism: <max allowed re-run variance>
risks:
  - id: RISK-0001
    summary: <one line>
    likelihood: low | medium | high
    consequence: low | medium | high
    class: R0 | R1 | R2 | R3
    status: open | mitigating | accepted | closed
    owner: <role or named human>
    mitigations: [<one per entry>]
    burn_down: <YYYY-MM-DD | null>
    reassessed_from: <class | null>
decisions:            # class assignment and reclassification history
  - id: DEC-0001
    work_item: WI-NNN-<slug>
    from_class: <R0..R3 | null>
    to_class: R0 | R1 | R2 | R3
    raised_by: agent | human
    approved_by: <named human | null>   # required to lower
    rationale: <why>
escalations:
  - id: ESC-0001
    work_item: WI-NNN-<slug>
    channel: RO | RA
    urgency: async | immediate
    reason: <trigger>
    recorded_at: <YYYY-MM-DD>
```

The schema is extensible: fields may be added in a later `version` without breaking existing readers. `class` is the severity signal.

## Boundary cases

See [`examples/boundary-cases.md`](examples/boundary-cases.md).