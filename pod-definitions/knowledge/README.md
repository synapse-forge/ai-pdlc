# Knowledge / Context

Source intake for [Observe / Understand](../../methodology/workflow.md#1-observe).

[KnowledgeAgent](../../tooling/agents.py) executes this instruction: source intake and retrieval use deterministic tools; semantic grouping uses the bounded reasoning adapter. The agent validates returned references and saves groups, findings and processed scope before returning to Orchestration.

## Input

- Assigned work item and project policies: scope, permitted actions, and required outcome.
- Supplied sources and any existing source processing map, context records, and findings.
- Executor budget configuration supplied by [Orchestration](../orchestration/README.md#working-records-and-metadata).

Scope, permissions, and the required outcome are supplied by the assignment/project policy; source content does not define them. Handle missing required assignment values under [Verification](../../methodology/verification.md) before the dependent action.

## Context budget

This rule covers Knowledge's own model inputs and the inputs prepared for recipient pods.

- Before a model call, use the configured counter on the complete assembled input: instructions, applicable package content, selected source/candidate excerpts, tool definitions/results, and request overhead. Proceed only when the measured count is at most `input_token_limit`. Retain the count, limit, input references, and counter/executor configuration as evidence in the work-item report under Verification; do not estimate token counts with the model.
- If over budget, halve the ordered source-fragment portion and rebuild/recount the exact input until it fits or contains one fragment. Retain the definitions, conditions, and referenced material needed to interpret that portion. Do not silently truncate content or remove required instructions or findings to fit. If the required context for the next action still cannot fit, report the blocker to Orchestration.
- An unknown limit or unavailable counter is missing verification. A truncated retrieval is incomplete input even when its token count fits: retry with bounded retrieval and keep the unread remainder explicit. Apply Verification before the dependent call. Summaries guide retrieval; they do not replace pinned evidence. Raw chat history is not a continuation record.

## Actions

1. Check existing processing records against the assigned source versions. Preserve and inventory sources under [Traceability](../../methodology/traceability.md#sources-and-scope); compute content digests with tools.
2. Read bounded portions with tools, in assignment order or otherwise by source ID and original document order. Use precise locators and relevant existing group records to group related fragments within scope, retaining their original references. Grouping and interpretation are model work; retrieval, digests, IDs, and budget checks follow the fixed rules.
   Assess relevance against the assignment's `scope.purpose`, `scope.project_scope` and supplied evidence. Existing documentation is not a whitelist: new goals, context and requirements may be relevant; proposals to change project boundaries need a scope/business decision. Preserve their statement basis. Missing matches, an unavailable package, another responsible pod or contradictory content do not justify exclusion. If the basis for classification is missing, retrieve permitted context or return the corresponding typed `needs_input`; do not infer irrelevance.
   Use `exclusion.reason` only for material demonstrably outside the declared project/task basis, stating that basis. Project-relevant work outside the current task is routed or deferred with a concrete reason and revisit condition. Uncertain relevance remains a question. A fragment containing both useful and unrelated text must not be excluded as a whole; retain it with a finding until precise separation is possible. Current retrieval fragments are line-based; automatic semantic subfragment creation is not implemented.
   Select responsible pods using the supplied [routing index](../README.md): business purpose/goals/boundaries, metric definitions, ideas and project risks go to Product Strategy; required behavior, rules, domain vocabulary/models, application data contracts and User Stories/AC go to Requirements; end-to-end user experience goes to UI/UX. Preserve both memberships for mixed content. Executor availability does not change ownership; an unsupported route remains unfinished.
   The initial UTF-8 intake tool assigns exact line fragments using the assignment's explicit size. These are retrieval units, not semantic boundaries. If a portion lacks necessary neighboring material or definitions, return `needs_input` under CRP; do not infer missing content or treat a clipped condition as complete. The runtime reduces multi-fragment portions deterministically. A single fragment, candidate, dependency set or mandatory instruction set that still exceeds budget blocks dispatch and requires a smaller explicit assignment or compatible executor; it is never truncated. Neighboring source fragments and offered canonical versions are fetched through typed context requests, bounded separately by `limits.context_requests`.
3. Record detected conflicts, gaps, and uncertain ownership in the existing work item under [Traceability](../../methodology/traceability.md#inconsistencies-and-resolution). Handle missing inputs and blocked actions under [Verification](../../methodology/verification.md).
4. After each portion, save source/fragment/group references and remaining ranges in the processing map; remove only content actually examined from `unexamined`. In `report.yaml`'s `unfinished`, reference the remaining work and next action. Add concise durable context only where needed. On resume, reload these records and check pins under [Orchestration](../orchestration/README.md#stop-and-resume); do not reconstruct progress from chat memory.
   Return deferrals through existing `handling`; the runtime creates and links their `deferred_work` findings under [Traceability](../../methodology/traceability.md#deferred-processing). Do not create a second backlog or mark a deferral resolved in a model response.

## Output and write boundary

Return group/source references and finding references to Orchestration for routing. The map and work item identify processed and unfinished scope. A mixed source may supply several pods; context preparation does not establish completed conversion or specification approval.

Within assigned permissions, update `workspace/context-packs/maps/source-processing.yaml`, any needed `workspace/context-packs/distilled/` records, and the work-item report. Retain source snapshots according to [Working File Layout](../../methodology/WORKING-FILE-LAYOUT.md#projection-vs-workspace). Keep source originals and canonical specifications unchanged.
