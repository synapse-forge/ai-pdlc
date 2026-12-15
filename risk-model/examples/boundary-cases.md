# Boundary cases

Worked cases that sit between two classes. Each shows the decision and the rule that decides it. Unless stated otherwise, gate decisions assume full governance.

## 1. Billing UI label + payment schema in one PR

- Situation: a copy-only change starts at R0; the same change set is proposed to include a schema change used by the payment service.
- Decision: reassess as R2 before using the expanded scope; TR reviews the scope change. Apply required R2 gates, including PO + TR + RO at merge and RA at release.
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
- Decision: likelihood is high; low, medium and high consequence yield R1, R2 and R3 respectively. Open a human gate (TR) at the next boundary before installation or reuse.
- Rule: agent growth is work, and first-of-kind work is a gate trigger.

## 5. Cosmetic R0 item on a path with a production incident

- Situation: an R0 copy fix on a service that just had an incident on the same path.
- Decision: reopen the gate regardless of class.
- Rule: a production incident on the affected path opens a gate.

## 6. Copy change across many shared surfaces

- Situation: cosmetic text that propagates through a shared component with documented copy regressions on those flows.
- Decision: R1, not R0.
- Rule: documented relevant failures establish high likelihood, stepping cosmetic work up one class. The number of flows alone does not establish likelihood.

## 7. Existing authentication description converted into an advisory draft

- Situation: a routine, source-only conversion with medium likelihood and medium consequence; no protected data access, system changes, or implementation authorization.
- Decision: R1 by the matrix; the auth topic alone does not force R3. At Brownfield Stage 1 the output remains advisory.
- Rule: assess the requested operation and authorized use; reassess before accepting governing requirements.

## 8. New production authorization rule approved as a specification

- Situation: a document change authorizes new production access behavior; no code has changed yet.
- Decision: forced R3; under full governance the spec boundary requires all roles and security sign-off.
- Rule: a governing specification carries the consequences of the behavior it authorizes.

## 9. Cosmetic edit after approval

- Situation: an approved artifact's wording changes; its operation still scores R0.
- Decision: the old decision does not approve the new candidate; under full governance the affected gate reopens with its required reviewers.
- Rule: the reviewed-content trigger overrides R0 sampling without automatically raising the class.

## 10. Uncertain consequence or critical exposure

- Situation: the permitted operation is known, but evidence does not exclude either medium or high consequence.
- Decision: use high consequence and record the uncertainty; low or medium likelihood yields a minimum R2, high likelihood R3.
- Rule: select the highest category not excluded by evidence. If access to secrets or protected data is itself unknown, suspend the affected action for clarification instead of recording `critical: false`.
