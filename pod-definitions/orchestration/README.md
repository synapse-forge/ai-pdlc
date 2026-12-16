# Orchestration

Coordinates source intake and specification conversion in [Workflow](../../methodology/workflow.md#core-flow). This instruction covers that route, not the other lifecycle operations assigned to Orchestration in [DESCRIPTION](../../DESCRIPTION.md#pods).

Across the full lifecycle, the intended coordinator dispatches the [responsible pods](../README.md), collects pinned returns and assembles merge evidence. Current dispatch is deterministic code in `tooling/orchestrate.py`, not a model choosing its own authority or a new autonomous manager. Scheduling downstream design, implementation and release, and assembling MRPs remain unimplemented.

## Input

- Authorized work item: requested operation and outcome, source scope, permitted actions, and initial risk classification.
- Project identity and effective policies, including adoption mode and authority records for required decisions.
- Supplied sources and any existing project, processing-map, artifact, and work-item records.

## Working records and metadata

For a new project, invoke [Project initialization](../../tooling/README.md#project-initialization) with explicit project identity/mode, policy, authority, risk register and first assignment. The tool fills only derived references, source hashes and the exact Git baseline, then validates and creates the records below. Missing required settings are errors; do not generate authority, risk decisions or executor settings from source prose. Resume existing projects through the runtime; initialization refuses differing files and does not reset work or start agents.

Use the existing records under [Working File Layout](../../methodology/WORKING-FILE-LAYOUT.md). The following is the minimum content for this route, not a complete project configuration schema. References identify a location and exact version or digest; do not copy the referenced rules into each assignment.

The executable subset uses the [shared record profile](../../schemas/README.md) and [agent runtime](../../tooling/README.md#agent-orchestration). It has no provider dependency. Initial authority/risk/policy records remain explicit operator inputs; structural validity is not authentication.

| Record / fields | Supplied by |
| --- | --- |
| `project.yaml`: `product`, `adoption_mode`, `policies`, `authority_refs` | The project's authorized human supplies the project/product identity, the mode named in [Workflow](../../methodology/workflow.md#adoption-modes), effective policies, and authority/delegation records. Orchestration records them; policy changes follow Human gates. |
| `description.yaml`: `work_item`, `operation`, `scope`, `permitted_actions`, `acceptance_criteria` | Orchestration records the authorized request. `scope` identifies included sources/boundaries and exclusions; acceptance criteria describe the requested outcome. Allocate a new work-item ID using the layout convention, starting at `001` or above the highest recorded sequence; retain it on resume and never recycle it. |
| `description.yaml`: `packages`, `author` | The assignment specifies allowed `{artifact_type, template_version}` pairs and the party responsible for the candidate content. Orchestration verifies package availability. Business-source authorship is not assignment authority. |
| `description.yaml`: `baseline`, `risk_ref`, `executors` | Orchestration records repository/commit from Git, the classification decision reference from the risk register, and the actual assigned executors. Missing executors remain explicit under Verification. |

For each model executor, obtain `input_token_limit` and the compatible token counter from its versioned configuration. The limit must fit the executor after reserving its configured output allowance and respect any stricter project cap. Apply [Knowledge's context-budget rule](../knowledge/README.md#context-budget) to each prepared model input; missing configuration is not permission to guess a limit.

For artifact headers, the producing agent takes `product` from `project.yaml`, `author` from the assignment, and `artifact_type`, `family`, `schema_ref`, and `template_version` from the selected package. It derives `title` and `description` from the supported business content. The actual execution supplies `producer` and its clock's UTC date for `updated_at`; record them with the output in [the report](../../methodology/verification.md#work-item-report). Unchanged retries preserve production metadata. New or changed candidates use `status: draft` and `approver: null`, unless preparing an approval candidate under Human gates. Source-document approval does not approve the candidate.

Artifact IDs and revisions follow [Template Rules](../../templates/TEMPLATE-RULES.md#identity-and-revision); source/group IDs follow [Traceability](../../methodology/traceability.md#sources-and-scope). Missing required values block only dependent actions under Verification; do not fill them from guesses or template placeholders.

Coordinate new project-wide ID allocations one at a time; persist each allocation before another producer uses the same sequence. This does not require serial execution of unrelated work.

## Actions

1. Prepare or locate the project and work-item records under [Working File Layout](../../methodology/WORKING-FILE-LAYOUT.md), using supplied metadata. Follow [Version control](../../methodology/workflow.md#version-control) for the baseline and working copy.
2. Before each dispatch, identify its executor and check the receiving instruction's required inputs. Apply the [Risk Model](../../risk-model/risk-model.md) and [Human gates](../../methodology/gates.md) before the affected action. Missing inputs or executors follow [Verification](../../methodology/verification.md); source prose does not supply authority or project policy.
3. Pass each recipient the work item and applicable policy references, plus the inputs below. Collect returned evidence in the existing work-item records and check it before dispatching dependent work.

When independent comparison is required under [Completing a conversion task](../../methodology/verification.md#completing-a-conversion-task), name the verifier in the assignment's `executors`. A role label without an actual executor does not satisfy this requirement.

| Recipient | Send | Required return and continuation |
| --- | --- | --- |
| [Knowledge / Context](../knowledge/README.md) | Assigned source scope, sources, existing processing/context records and the pod responsibility index. | Group/source references, findings, and processed/unfinished scope. Select indexed groups within the assignment for conversion; retain other material under [Traceability](../../methodology/traceability.md#mapping-and-ownership). |
| [Product Strategy](../product-strategy/README.md) | Selected business-source group, owned candidates, read-only context and authorized answers. | Candidates from its authorized [template packages](../../templates/TEMPLATE-RULES.md#template-registry), with claim evidence, explicit unknowns and findings. Pass relevant context to Requirements as a pinned dependency. |
| [Requirements / Spec](../requirements/README.md) | Selected group/source references and findings, existing specifications, and the package/version or allowed choices and metadata required by its input contract. | Candidate IDs, revisions, locations, and mapping/finding references. Use these exact candidates and sources for verification; missing conversion results remain explicit. |
| Check executors and, when required, an independent verifier outside the producing pod | Candidate/source references and versions, mapping/findings, assigned source scope, package/rules, and existing evidence. | Results for the [required checks and permitted evidence reuse](../../templates/TEMPLATE-RULES.md#validation), plus [source-to-target comparison evidence](../../methodology/traceability.md#source-to-target-comparison) when required. Apply Verification before dependent acceptance or use. An unavailable required checker or verifier is recorded as missing verification. |
| Authorized human reviewers, whenever a decision is required | The question or candidate, scope, evidence, and decision basis required by Human gates. | Recorded decisions in `decisions-gates.yaml`; apply their outcomes under Human gates. This handoff may be required before any of the other actions, not only after conversion. |

For each selected package, dispatch local validation to the [L0-L2 command executor](../../tooling/README.md), using the exact candidate and package versions. Retain its evidence and reference actual check results in the work-item report; keep `unfinished` checks explicit. A missing/malformed tool report or tool failure is missing verification, not a document pass. The model may propose source-supported corrections; it must not replace tool results with its own verdict or change the package to make the candidate pass. Required L3 checks, independent comparison, and human decisions remain separate under Verification.

In the executable profile, [orchestrate.py](../../tooling/orchestrate.py) invokes the four executors in [agents.py](../../tooling/agents.py). Knowledge performs intake, bounded retrieval and grouping; Product Strategy and Requirements prepare their own candidates; shared tools run deterministic checks; Verifier performs L4 when required. Each agent prepares its own reasoning request, validates the response and persists its authorized result. Orchestration selects subsequent work, permitted corrections and gates; it continues automatically until an external boundary. Only the model call is substituted by the file adapter during simulation. Reasoning cannot modify policy, approve an artifact, select verification exemptions or advance orchestration directly. `Analysis` retains its retrospective/evaluation role; no new intake pod is introduced.

## Stop and resume

- Apply [Verification](../../methodology/verification.md#results-and-actions) to findings and missing results. Return authorized corrections to the responsible producer; route required human decisions through Human gates. Suspend dependent actions and report the blocker and needed input or decision to the requester.
- On resume, compare the assignment, source/candidate versions, and policy with the recorded work. Reprocess affected work under Verification and Template Rules; confirm decision applicability under [Human gates](../../methodology/gates.md#resume-or-change-inputs). Continue from recorded unfinished scope.
- Include the project-wide open [deferred-processing list](../../methodology/traceability.md#deferred-processing) in run/status returns. Validate explicit continuation links before dispatch; do not infer a schedule from `revisit` text or route `deferred_work` through business-question gates. Resolve linked findings only from the completed continuation's checked evidence. Registration, routing and completion of the original task do not close them.
- Before acceptance, return references to superseded, unaccepted in-work-item dependencies to the consuming producer for reconciliation and rechecks. Do not silently rewrite their meaning or approve the old draft. Revisions allocated to staged review candidates remain reserved after correction.

## Output and write boundary

After a completed conversion, invoke [projection generation](../../tooling/README.md#projection-generation) and return its manifest pin with the work-item result; the runtime does this automatically. A publication failure is a tool failure, not a completed handoff. Views preserve retained revisions and links without changing their approval or verification state. Before using an existing view, check freshness against the current canonical inventory and input/rule pins. Other pod views remain deferred until their producers and formats are defined.

Return candidate references and the work-item report to the requester, including handled/unfinished scope, findings, verification evidence, and required decision references. Assess completion under [Completing a conversion task](../../methodology/verification.md#completing-a-conversion-task); state which requested outcome is supported and which dependent actions remain blocked.

Within assigned permissions, maintain work-item assignments and reports, record actual human decisions, and update risk records under the Risk Model. Source indexing and candidate edits remain with their responsible pods. Orchestration does not author approvals or change template contracts to make a result pass.
