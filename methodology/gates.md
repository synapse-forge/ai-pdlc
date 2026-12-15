# Human gates

This file defines how the orchestrator selects and records human decisions. Risk classes and triggers belong to the [Risk Model](../risk-model/risk-model.md); check results and readiness belong to [Verification](verification.md).

## Select required gates

1. Identify the requested operation, scope, and decision boundary from its contract. Saving a draft is not accepting a specification or authorizing implementation.
2. Collect the gates and reviewers required by the operation, risk class, forced triggers, and project policy. Apply only boundaries the operation crosses. Combine overlapping requirements for the same operation, boundary, and candidate in one review, retaining every required reviewer and basis in the work item.
3. Apply the recorded [adoption mode](workflow.md#adoption-modes):

| Mode | Enforcement |
| :--- | :--- |
| Brownfield Stages 0–2 | Record findings and applicable gate recommendations without blocking advisory output. This does not establish baseline approval or implementation readiness. |
| Brownfield Stage 3 | Enforce the gates explicitly selected by project policy for the relevant boundaries/triggers. |
| Brownfield Stage 4 / greenfield | Enforce all applicable gates. |

`project.yaml` records the adoption mode and project policies. Missing or ambiguous settings do not mean "no gates": suspend the dependent acceptance or action and request clarification. Adoption mode does not expand access or write permissions. Changes to mode or enforced gates require a recorded RO decision and the reviews required by the still-effective policy; a proposed policy cannot authorize its own adoption. An explicit check result of `review` must be resolved before approval as required by Verification, regardless of the adoption mode.

Specification acceptance requires PO authority at every risk class: `spec:PO` for R0/R1, plus the existing R2/R3 reviewer sets. An adoption mode that does not enforce that decision can return advisory conversion but cannot accept a specification. This operation boundary does not add a gate to every draft conversion.

## Prepare and record a decision

Use the existing work item's `decisions-gates.yaml`; reference evidence in `report.yaml`. Record:

- Decision ID, operation/boundary, scope, and the gate's basis: adoption mode, risk class, triggers, and policy version.
- Candidate repository/commit, artifact revisions, pinned dependencies, and evidence references, following [Version control](workflow.md#version-control).
- Named reviewer, role or recorded delegation, decision date, outcome, and any conditions or requested changes.

Reviewers follow the [role authorities](../DESCRIPTION.md#roles); an agent cannot approve, and the author cannot approve their own artifact. Every required reviewer must decide. Missing authority or conflicting decisions suspend the dependent action and follow the Risk Model's escalation path.

Review the complete proposed candidate, including intended `status`, `approver`, and `revision` changes; keep it outside the accepted baseline until the required decisions are satisfied. Approval covers that exact candidate; applying it is not an additional unreviewed edit. Populated review metadata alone is not an approval record.

For a blocking business-source question, the local documentation route emits `resolution:<finding-id>` for PO with the exact question, scope and basis digest. The reviewer records the answer in the decision's `reason` and pins any supporting evidence. The owning agent must apply the answer and recheck affected content before continuation. A typed context request retrieves permitted evidence without a human decision; configuration and scope/risk changes require an explicit fix/reassessment. Question resolution does not approve the resulting specification, waive risk-based gates or change framework instructions. Missing technical instructions remain a framework/configuration gap; a source answer cannot repair them.

## Act on the result

| Outcome | Action |
| :--- | :--- |
| `approve` | Authorize only the recorded candidate and operation, once all stated conditions and Verification requirements are satisfied. |
| `revise` | Return the requested changes to the producer; recheck and obtain a new decision for the revised candidate. |
| `reject` | Do not apply or promote the candidate; record the reason. |

Silence or timeout is not approval. A human decision never changes an automated check result. Preserve decisions and their evidence when recording later decisions.

## Resume or change inputs

Before acting after a pause, confirm that the candidate, pinned dependencies, applicable policy, and reviewer authority still match the decision. Re-evaluate changed inputs and obtain affected decisions again, including after cosmetic edits. Adding evidence alone does not invalidate unchanged reviewed content. A retry reuses an existing matching decision; it does not create approval or make a previous decision apply to changed content.
