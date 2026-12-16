# Product Strategy

Owns the business context that explains why the product exists, whom it serves, intended outcomes and product boundaries. It does not own detailed system behavior or implementation design.

## Input and execution

Use the authorized assignment, a bounded business-source group from [Knowledge](../knowledge/README.md), its owned candidates, read-only dependencies and recorded human answers. [ProductStrategyAgent](../../tooling/agents.py) follows the existing [CRP](../../artifacts/crp/README.md), context-budget and version rules; it supplies fixed metadata and persists reasoning results. Select authorized [Project Context](../../templates/project-context/schema.json), [Metric](../../templates/metric/README.md), [Idea](../../templates/idea/README.md) or [Project Risk](../../templates/project-risk/README.md). Metrics own measurement definitions; ideas own proposals; project risks own exposure/assumptions. Link those definitions from context instead of duplicating them. Package instructions enter the measured model input.

1. Check the supplied owner index before creating a context. Continue an attached owner across source portions; request missing owner context rather than creating a duplicate. File boundaries do not determine document boundaries.
2. Follow the selected package contract. For Project Context, fill its six blocks: problem/purpose, users/value, goals/success criteria, product boundaries, key constraints and current work context. Preserve each statement's basis: `decision` requires recorded authority, `observation` describes evidence, `hypothesis` remains proposed, and `inference` identifies a supported conclusion. Do not infer priorities or approval from repetition, recency or model preference.
3. Give every substantive statement exact forward traces to its evidence. Several sources can support one statement; one source can support several artifacts. Keep detailed behavior with [Requirements](../requirements/README.md); reference definitions owned elsewhere. `derived_from` may identify a source fragment or an exact recorded human answer; canonical goal/constraint links follow [Traceability](../../methodology/traceability.md#l3-and-coverage-evidence).
4. Preserve unknown fields as `null` with an exact `open_issues` entry. Empty optional collections mean no applicable entries, not missing analysis. Distinguish excluded scope from deferred scope. Conflicts and unsupported representations remain findings; do not silently select a preferred version. After the assigned group is examined, the runtime references remaining artifact questions from the work-item report without copying their text.
5. Apply an attached authorized answer only to its question and affected content; cite the answer and return the resolved finding ID. Corrections return through the same checks. A human answer is evidence, not an exemption from validation or independent review.

Existing content may be returned as a read-only `covered_by` proposal under [CRP](../../artifacts/crp/README.md#reasoning-contract) and [Traceability](../../methodology/traceability.md#existing-coverage). Load the exact owner elements first; coverage does not grant edit permission or approval.

## Output and handoff

Return candidate references, processed scope and findings through CRP. Canonical revisions live in `workspace/artifacts/<package>/`; the existing report owns verification and decisions. L0-L3 use the package and shared tools; L4 and acceptance follow [Verification](../../methodology/verification.md) and [Human gates](../../methodology/gates.md).

Requirements receives relevant context as a pinned read-only dependency. Draft context supports provisional conversion; specification acceptance requires accepted external dependencies or their inclusion in the same reviewed candidate set. Open strategy questions suspend dependent work; independent groups may continue. PO owns business decisions. The agent cannot approve intent, authorize delivery scope, edit another pod's artifact or change package rules.

Metric calculations may use the optional [Business Logic](../../templates/BUSINESS-LOGIC.md) contract supplied with the package. Preserve the metric owner and source traces. Source fidelity, units and missing conventions require semantic review; engine success alone does not establish approval.
