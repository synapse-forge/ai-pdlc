# Verification

## Scope

Verification results apply only to the recorded artifact versions, rule versions, and scope. Required checks and criteria for the requested operation come from the applicable contracts and policies; template validation levels are defined in [Template Rules](../templates/TEMPLATE-RULES.md#validation). If required checks or transition criteria are undefined, record the gap and do not declare the result ready for that transition.

A check result, a document's review state, and readiness for an operation are separate. Passing a check establishes only that its stated condition is satisfied within the checked scope.

## Responsibility for conversion verification

| Participant | Responsibility |
| --- | --- |
| Producing pod / check executors | Run required deterministic checks under applicable contracts, including Template Rules, and retain actual results. Self-review may find defects; it does not establish independent verification. |
| Independent verifier | Outside the producing pod, inspect sources and candidates under [Source-to-target comparison](traceability.md#source-to-target-comparison). Return evidence and findings; corrections go to the producer and are rechecked. |
| Orchestration | Record actual executors, collect evidence, and assess it against the assignment's acceptance criteria. Missing execution remains missing verification. |
| Authorized human reviewers | Make the decisions required by [Human gates](gates.md). A comparison result is evidence, not an approval decision. |

For a manual simulation, an agreed human who did not produce the reviewed candidate can perform the independent comparison. One assistant switching between producer and reviewer roles remains self-review. Manual inspection must be labelled manual; it does not turn an unexecuted automated check into a pass.

## L4 semantic review

[VerifierAgent](../tooling/agents.py) executes this review through the shared reasoning adapter. It checks the returned candidate/comparison-target versions, examined scope and executor identity, then records evidence. Existing-coverage proposals follow [Traceability](traceability.md#existing-coverage); they require independent L4 before completed reuse even in a draft task. Independence includes the proposer, not only the target document's original producer. It does not edit candidates or grant approval. Separate executor identities remain declarations; actual independence must be established by the assigned execution environment.

L4 uses the existing [source-to-target comparison](traceability.md#source-to-target-comparison); it is not an additional duplicate review. The verifier receives pinned source scope, exact candidates, applicable package/instructions and relevant findings/decisions through [CRP](../artifacts/crp/README.md).

Closing [deferred processing](traceability.md#deferred-processing) requires this same independent comparison and a completed continuation without limitations. A new task or a successful draft save is not evidence that the deferred material was transferred.

- Check fidelity in both directions, retained conditions/exceptions, contradictions, ownership and clarity. Assess sufficiency only for the assignment's requested outcome, not hypothetical future projects.
- Separate demonstrated transfer defects from source gaps faithfully retained as questions. A faithful unknown is not itself a conversion error. Suggestions about value/simpler alternatives remain recommendations unless an explicit acceptance criterion is violated.
- Return inspected scope, exact versions, result, observations and supporting evidence; do not correct the candidate or approve it. Missing context is incomplete verification. Producer corrections require deterministic rechecks and affected L4 comparisons.
- Independent verification requires an actual separate executor outside the producing pod. A different role label or an `independent` string alone does not establish separation. The file adapter checks declared identities; trusted operator assignment remains responsible for actual independence.
- A later verifier may close a recorded L4 defect only against a changed candidate or corrected coverage for the affected source/targets, re-examined scope and retained evidence. Changing an unrelated coverage claim does not resolve it. Replacing rejected coverage with a new candidate retains L4. Source conflicts still require unambiguous source/precedence evidence or an authorized human decision.
- L4 receives candidates relevant to its assigned source portion, including both producing pods for mixed content. Identify observation targets explicitly when several candidates are inspected; corrections return to their actual owner. A source gap follows the question-decision route under the [CRP reasoning contract](../artifacts/crp/README.md#reasoning-contract) and is not an automatic correction instruction.

## Results and actions

| Result | Required action |
| --- | --- |
| `pass` | The checked condition is satisfied. Continue the remaining required checks; this result alone does not authorize a transition. |
| `error` | Record the violated rule and affected elements. Correct only within authorized scope and using available evidence, then recheck. Request a human decision when the correction requires authority or a decision the agent does not have. |
| `incomplete` | Record the missing information or dependencies and affected elements. Seek evidence from permitted sources or request the necessary decision; suspend the dependent action. Do not invent missing facts. |
| `review` | State the question requiring human judgment before approval. Record the decision against the reviewed version and follow its outcome; receiving a reply does not itself authorize continuation. |

A `review:<artifact>:<revision>:<check>` gate records PO judgment for the exact check/evidence and version. `report.review_resolutions` records satisfaction separately; the original check remains `review`. Revised candidates require a new decision. An approval of review never overrides `error`, `incomplete`, missing execution or other gates.

Historical acceptance retains exact decision-basis bytes. Consumers verify those retained versions and current applicable policy, named reviewer authority, work-item risk and decision revocation. A decision/escalation for another work item does not invalidate an accepted work item; unscoped risk entries remain applicable. Reuse also checks acceptance along canonical dependency chains, so an upstream revocation blocks its consumers. Changed applicable policy/risk requires reassessment; historical evidence is not overwritten.

## Continuation and evidence

- An invalid check configuration, tool failure, or required check that did not run is not `pass`. Record the cause and which checks have no result; do not infer an artifact defect from an execution failure.
- Suspend actions whose required checks failed, lack results, or remain incomplete. For draft-only returns, apply the specific [completion conditions](#completing-a-conversion-task) below. Other work may continue only when its independence from the blocked result is established; missing dependency links do not establish independence.
- Transition only when the requested operation's criteria and the decisions required by [Human gates](gates.md) are satisfied. Resolve a check's explicit `review` requirement before approval. Saving a draft or advisory output does not establish baseline approval or implementation readiness.
- Retain all findings and evidence. A human decision is recorded separately and does not overwrite an automated result or make an unresolved required check pass. Changes to checked inputs require verification of the changed result and affected dependencies before relying on it.
- Record checked scope, versions, findings, and evidence references in the work item's `report.yaml`; record human decisions in `decisions-gates.yaml`, as specified by the [Working File Layout](WORKING-FILE-LAYOUT.md). Report unfinished checks explicitly.
- For source conversion, apply [Traceability](traceability.md) to source/target coverage, inconsistencies, and resolution evidence; a resolvable link alone does not prove a faithful transfer.

## Completing a conversion task

- Match the requested outcome and source scope in `description.yaml` against returned candidates, processing records, checks, comparison evidence, and required decisions. Account for unfinished material explicitly; a report or saved file alone does not establish that the acceptance criteria were met.
- For a draft-only assignment, L0/L1 must pass and no known artifact-validation `error` may remain to declare the task complete. Run applicable L2/L3 checks; record unavailable execution. `incomplete`, `review`, or missing L2/L3 results do not block return when the assignment's acceptance criteria and governing policy explicitly permit those limitations. Report them and blocked uses; otherwise return partial work without claiming completion.
- Independent source-to-target comparison is required for verified conversion or specification acceptance, or when the assignment or governing policy requires it. A draft-only return may otherwise omit it, recording that it was not performed. Completed existing-coverage reuse is the exception described above; an unverified proposal cannot substitute for a conversion result.
- Accept a specification only when required checks and independent comparison support that operation for the exact candidate and its dependencies, with no unresolved blockers, and required Human gates are satisfied.
- In the local route, check the exact staged approval revisions through L0-L4, including links between revisions in the same set. After required decisions, publish those unchanged bytes and record `accepted` evidence in the work-item report. External canonical dependencies need current acceptance evidence; drafts may use provisional dependencies. Publication requires a registered content commit matching the staged bytes; it creates no Git commit or merge.
- Handoff as ready for design or code additionally requires the receiving pod's declared input and readiness criteria for the requested scope. If those criteria or required evidence are missing, report that gap; specification approval alone does not establish readiness.

## Architecture handoff

An assignment may request `acceptance_criteria.architecture`: an explicit work slice and stable-ID criteria for context, behavior and constraints. Each criterion names the expected artifact type and the information needed. The operator sets this project minimum; the model must not invent it. No architecture handoff is claimed when it is absent.

L4 returns `readiness` entries for the supplied criteria: result, exact artifact/element refs and concise supporting evidence. Review only criteria supported by the assigned candidates; other portions remain pending. A criterion passes only when the referenced content satisfies its stated requirement. Missing applicability, dependencies, thresholds or intended behavior are gaps. Observations, hypotheses and inferences are not authorized implementation intent.

Orchestration marks the slice ready only after specification acceptance, matching L0–L4 evidence, satisfied review requirements/gates, accepted dependencies, and a passing L4 entry for every criterion. Refs must resolve to the accepted candidate set or its accepted dependencies. Behavior/constraint evidence must have `decision` basis; observations and proposals cannot silently authorize implementation. Open blockers, unprocessed scope and test executors prevent readiness. Conversion completion and document approval alone are insufficient. This evaluates inputs to Architecture; it does not execute that pod or establish readiness for coding.

## Work-item report

Orchestration collects actual pod/tool returns in the existing `report.yaml`; each producer supplies its output and each checker supplies its evidence. Minimum content:

| Field | Content |
| --- | --- |
| `work_item` | The assignment's unchanged ID. |
| `outputs` | Candidate `artifact_id`, `revision`, `location`, actual `producer`, and `updated_at`; retain earlier returned versions. |
| `approval_candidates`, `accepted` | When acceptance is requested: exact staged revisions, then published references and the decision/configuration/dependency/evidence pins supporting acceptance. Staged metadata alone is not acceptance. |
| `checks` | `check`, `scope`, `input_refs`, `rule_refs`, `executor`, `result`, `evidence_refs`. Pin inputs/rules and record tool/model version/configuration where used. Include source-to-target comparison evidence and its limits under Traceability; identify manual comparisons as manual. Record reused evidence and its basis under Template Rules. |
| `findings` | Findings owned by this work item, using [Traceability](traceability.md#inconsistencies-and-resolution); reference questions owned elsewhere. |
| `unfinished` | Unprocessed scope, missing results, and blocked actions, with their cause and needed input/decision. Reference the source map instead of copying its inventory. |
| `decision_refs` | References to actual records in `decisions-gates.yaml`; do not copy decisions into check results. |

Record repository/commit for checked or reviewed content under [Version control](workflow.md#version-control). Pending checks belong in `unfinished`, not in `checks` with an invented outcome. Empty collections mean no entries have been recorded, not that checks passed or the requested operation is complete. The bounded file route validates these records with the [shared schema](../schemas/README.md); schema conformance is not evidence that a check ran.
