# Risk model

Every work item is sized by risk before an agent touches it. A likelihood × consequence assessment yields a class (R0–R3); the class constrains autonomy, and applicable gates are selected under [Human gates](../methodology/gates.md). This file is the canonical home for classes, rules, escalation, and the risk register schema.

## Scoring

Classify the requested operation: its data access, side effects, and the downstream use it authorizes. Source-only conversion into an advisory draft does not authorize implementation. Accepting or changing a governing specification carries the consequences of the behavior it authorizes. A topic mentioned in a document is not itself access to protected data or a change to that system.

1. Establish the operation's scope and whether a critical consequence applies. If scope or critical exposure cannot be established, suspend the affected action and request evidence or an RO decision; unknown is not `critical: false`.
2. Select `likelihood` and `consequence` under the [matrix criteria](scoring/matrix.md). For an uncertain axis, select the highest category not excluded by the available evidence; if none can be excluded, use `high`. Record the uncertainty in `rationale`.
3. Read the matrix minimum; `critical: true` overrides it to R3. Defaults below describe consequence floors, not an alternative scoring method. Record both axes, `critical`, and the facts/evidence supporting them in the existing classification decision.
4. Set `to_class` at or above that minimum. Explain a higher class in `rationale`. Retain a previously assigned higher class until a named RO authorizes lowering; no decision may go below the current assessed minimum.

The operator supplies the initial assessment. Agents may propose reassessments from permitted evidence; code checks the recorded inputs and class, not the truth of the assessment. Missing assessment fields stop execution and must not be inferred from source prose by the initializer.

## Classes

| Class | Typical work | Autonomy | Human gates |
| :--- | :--- | :--- | :--- |
| R0 — Cosmetic | copy, formatting, non-critical UI text | Full agent autonomy | Sampled TR audit |
| R1 — Standard | CRUD, tests, internal tooling | Agent works, evidence reviewed | TR at plan and merge; RA at release |
| R2 — Core | schema changes, auth, payments, migrations | Human-in-the-loop planning | PO, TR, RO from spec to merge; RA at release |
| R3 — Critical | secrets, PII, compliance, infra, rollback | Human-led, agent assists | All roles at every stage; security sign-off; RO + RA dual release sign-off |

Apply gates only at boundaries the operation crosses. For R2, "spec to merge" means spec, design, plan, and merge; for R3, "every stage" means every applicable human decision boundary, not every agent step. A document-only operation does not introduce a release stage.

## Class rules

- Classes attach to **work items**, not projects or teams, and can change mid-flight.
- **Raising** a class is cheap and agent-initiated; **lowering** always requires a named human with RO authority and cannot bypass the assessed minimum.
- **Agent growth is work**: a new skill, tool, or crew is itself a work item and earns its class before it can be installed or reused.

## Checks and human gates

Risk class contributes gate and evidence requirements; it does not select validation levels. Apply [Template Rules](../templates/TEMPLATE-RULES.md#validation) at every class and [Verification](../methodology/verification.md) to handle results; a failed check alone does not change the risk class. [Human gates](../methodology/gates.md) defines selection by adoption mode, decisions, and continuation.

## Forced gate triggers

A forced gate is added regardless of class when a trigger below applies. Enforcement follows the recorded adoption mode under [Human gates](../methodology/gates.md); advisory output is not an accepted baseline.

| Trigger | Required action / reviewers |
| :--- | :--- |
| Scope, dependency, or blast-radius change | Reassess immediately; TR reviews the change before the expanded scope or changed dependency is used. Add reviewers required by the resulting class. |
| First-of-kind model, tool, skill, or pattern | TR at the next boundary, before installation or reuse. |
| New external tool, package, service, or integration | TR supply-chain review before use; add RO security sign-off when critical consequences apply. |
| Critical consequence, as defined below | Forced R3 and its required reviewers before the affected action. |
| Production incident on the affected path | RO before continuing affected work; RA also reviews operational actions. |
| Change to reviewed content or pinned dependencies | Invalidate the affected decision, including for cosmetic edits; obtain a new decision from its required reviewers plus any newly applicable reviewers. |

## Consequence vs likelihood

- Consequence sets the floor; likelihood only steps process up, never below the floor.
- Critical consequence (secrets, PII, compliance, infra, rollback, production auth) is forced **R3** in every cell of the matrix.

This includes actual access to protected data or secrets and operations changing or authorizing changes to those critical surfaces. Non-production auth remains subject to the R2 default and matrix; protected data, secrets, infrastructure changes, or other critical consequences still force R3.

## Default class

| Work type | Default |
| :--- | :--- |
| copy, formatting, non-critical UI text | R0 |
| CRUD, tests, internal tooling | R1 |
| schema changes, auth, payments, migrations | R2 |
| secrets, PII, compliance, infra, rollback | R3 |

These are the matrix minima for the listed consequences before a high likelihood raises the class. Where several work types apply, use the highest applicable consequence; assess actual operations, not topic keywords. Uncertainty and reclassification follow Scoring above.

## R0 sampling

- R0 work runs fully autonomous under a sampled TR audit.
- The project policy records the audit selection rule and timing. Sampling does not waive forced gates or gates required by the requested operation.
- Promote an R0 item to evidence review when it triggers a forced gate, gains blast radius, or lands under a first-of-kind pattern.

## Escalation

- Every escalation lands on RO (stop-work authority) or RA (operations).
- Asynchronous for R0 and R1; immediate for R2 and R3; always recorded in the register. Asynchronous notification does not authorize a dependent action while its required decision is missing.
- Drift and non-determinism limits require a defined measure and executor before they can trigger escalation; see Tolerances below.

## Tolerances

Automated drift and non-determinism measurement is not implemented. Both `tolerances` values must be `null`; non-null settings are rejected, not silently ignored. `null` means no automated tolerance monitoring, not unlimited acceptable drift. Findings still follow [Verification](../methodology/verification.md). Numeric limits require defined metrics, units, measurement scope and an executor before support is added.

## Risk register schema

Single shared governance register at `workspace/risks/risk-register.yaml`. Every pod uses it for work-item assessments, class decisions and escalations. The [Project Risk package](../templates/project-risk/README.md) separately retains risks and assumptions of the processed project. Cite those artifacts when they inform an assessment; do not copy them into R0-R3 classifications automatically.

```yaml
version: 0.2.0
product: <product>
tolerances:
  drift: null
  non_determinism: null
risks:
  - id: RISK-0001
    summary: <one line>
    likelihood: low | medium | high
    consequence: low | medium | high
    critical: true | false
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
    likelihood: low | medium | high
    consequence: low | medium | high
    critical: true | false
    raised_by: agent | human
    approved_by: <named human | null>   # named RO required to lower
    rationale: <assessment facts and evidence references; uncertainty or retained higher class>
escalations:
  - id: ESC-0001
    work_item: WI-NNN-<slug>
    channel: RO | RA
    urgency: async | immediate
    reason: <trigger>
    recorded_at: <YYYY-MM-DD>
```

The executable subset is `risk_register` in [shared schemas](../schemas/records.schema.json). New fields/versions require explicit schema and executor support; unsupported settings must not be silently ignored. `class` is the severity signal.

`validate_records.py` checks the assessed minimum for risk entries and classification decisions. The controller also checks reclassification authority, requires the current decision's `critical` flag to match the assignment's `critical` trigger, and requires high likelihood for a recorded `first_of_kind` trigger. Initial facts and trigger completeness remain operator/assessor responsibilities. Version 0.1.0 registers are not migrated automatically: retain them and supply an explicit 0.2.0 record with evidence-backed assessments before running.

## Boundary cases

See [`examples/boundary-cases.md`](examples/boundary-cases.md).
