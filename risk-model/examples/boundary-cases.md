# Boundary cases

Worked cases that sit between two classes. Each shows the decision and the rule that decides it.

## 1. Billing UI label + payment schema in one PR

- Situation: a copy-only change starts at R0; the same change set also edits a schema used by the payment service.
- Decision: reclassify to R2; reopen merge with TR + RO.
- Rule: scope, dependency, or blast-radius change forces reassessment whatever the initial class.

## 2. Internal schema migration, no external exposure

- Situation: a schema change to an internal analytics table, contained and reversible.
- Decision: R2, not R3.
- Rule: high consequence that is not critical stays R2 when likelihood is low.

## 3. One-line change touching a PII field

- Situation: a tiny edit that reads or writes protected data.
- Decision: forced R3.
- Rule: critical consequence is a floor; likelihood only steps process up, never below it.

## 4. First-of-kind skill or tool authored for reuse

- Situation: a new skill, tool, or crew written for later reuse using a model or pattern no one has used before.
- Decision: open a human gate (TR) at the next boundary; the item carries a class before it can install.
- Rule: agent growth is work, and first-of-kind work is a gate trigger.

## 5. Cosmetic R0 item on a path with a production incident

- Situation: an R0 copy fix on a service that just had an incident on the same path.
- Decision: reopen the gate regardless of class.
- Rule: a production incident on the affected path opens a gate.

## 6. Copy change across many shared surfaces

- Situation: cosmetic text that propagates through a shared component touched by many flows.
- Decision: R1, not R0.
- Rule: high likelihood (broad surfaces, error-prone) can step cosmetic work up one class.