# Traceability

## Sources and scope

Knowledge maintains `workspace/context-packs/maps/source-processing.yaml` with this minimum content:

| Collection | Required content |
| --- | --- |
| `sources` | `artifact_id`, `revision`, `digest`, `location`, `authority`, `status`; `fragments` contain `element_id` and a precise `locator` in that version. Unknown source authority/status is `null`. |
| `groups` | `id` and `members`: source references using `artifact_id`, `revision`, and `element_id` for fragments. |
| `work_items` | `work_item`, `analysis_scope`, `unexamined`, `unavailable`, `unsupported`, and `handling`. Scope and pending material reference assigned sources/fragments. Each handling entry has `source_ref` and applicable `finding_refs`, `deferral` (reason and revisit condition), `exclusion` (reason), or `covered_by` (exact existing target element references), under [Mapping and ownership](#mapping-and-ownership). |

Reuse recorded identities. For new sources use `SRC-NNNN`, for groups `GRP-NNNN`, and for fragments `E-NNNN` within the source: start at `0001` or above the highest retained number in the relevant scope and persist before handoff. Source IDs must be project-unique and unambiguous against canonical artifact IDs; preserve existing IDs and report collisions rather than silently rebinding them. Keep fragment IDs outside the original file when it has none; preserve them across versions only when identity is established. Do not reuse removed IDs for different content.

Pin the source's immutable external revision when available; otherwise use its tool-computed SHA-256 digest of retained bytes as `revision`. Record `digest` as `sha256:<lowercase hex>` in either case. Retain original content unchanged at an immutable location or in `workspace/sources/`; never silently rebind a version pin. A digest or mutable URL alone is insufficient to recover evidence. For an unavailable input, retain its supplied locator and mark unknown version/digest as `null`; it is not usable as a pinned source until retrieved and verified.

The local intake profile also records `origin`, the assignment's supplied file locator. Distinct origins retain distinct source identities even when their bytes match. A later version at the same recorded origin retains the source ID and old snapshot; its line fragments get fresh IDs because line positions do not establish fragment identity. Rename/identity reconciliation is explicit, not inferred from equal bytes.

Before converting sources into canonical artifacts, index the incoming sources and group related content, retaining references to the original files or fragments. Use these groups to select the material for conversion.

Record analysis scope and unfinished material in the map as work progresses. Group references pin the map version; retain earlier memberships through version control. Canonical forward links own derivation relationships; processing-map `covered_by` records own existing-coverage proposals.

## Mapping and ownership

- One source may supply several artifacts; one artifact may combine several sources. Split mixed content by responsibility and the selected packages, not by input-file boundaries.
- Before adding a definition, search canonical definitions by ID, subject, applicable conditions, and behavior; reuse a match. For new content, extend a document whose scope unambiguously owns it. If none fits, create a candidate only when its scope and package are authorized by the assignment; otherwise request a scope decision. If ownership overlaps or remains uncertain, record a finding and resolve it under [Inconsistencies and resolution](#inconsistencies-and-resolution) before placing the definition.
- Store forward links in the canonical artifact using its package contract. For raw-source `derived_from` links in either package, `from` is the local element, `artifact_id` is the source ID, `revision` pins its version, and `element_id` identifies the source fragment. Omit `element_id` only for a whole-source link.
- The source processing map owns source identities, fragment locators, and handling records. Derive source-to-target lists and `projection/trace-catalog.yaml` from canonical forward links and processing-map coverage proposals, preserving their different meanings; do not maintain a second independently edited set of relationships. Target references include artifact revision and element ID where applicable.
- Account for each examined fragment through mapped targets, an existing-coverage proposal, a finding, a deferral with a revisit condition, or an exclusion with a reason. These outcomes can coexist for partially represented content; a link does not erase its unresolved parts. Unexamined material remains explicit.
- If no available, authorized package can represent relevant content, retain it as an unresolved representation finding. Do not invent fields, create a package, or discard the content during conversion.

## Deferred processing

`handling.deferral` retains the reason and revisit condition for an exact source fragment. The runtime creates a `deferred_work` finding in the originating work item's report and adds its ID to `handling.finding_refs`. The finding owns responsibility and `open`/`resolved` state; its readable issue is derived from the deferral. The emitting pod remains accountable until continuation is assigned. A deferral is not a business question and does not automatically invoke a human gate. Unknown relevance, authority or missing facts use the existing question routes.

An authorized continuation assignment names `resumes_deferrals: [{work_item, finding_id}]` and lists the source versions containing those fragments. Its processing scope is exactly the linked fragments; other source work needs a separate assignment. Neighboring text in those source versions remains available through bounded context requests. Registering the continuation explicitly confirms that revisiting is now authorized; free-text `revisit` is not an executable trigger. Registration leaves the originating finding open. Only linked deferrals intersecting the current portion are supplied to reasoning, with evidence pinned to the original immutable return.

Continuation source entries retain the recorded origin and explicit digest; intake reads the preserved snapshot, even if the original file has moved or changed. It never substitutes current bytes for a pinned version. Before closure, revalidate comparison inputs and output hashes. Missing or changed closure evidence is an explicit status error, not a silently hidden closed finding.

Orchestration closes the linked findings only after a completed conversion without limitations, exact fragment representation and passing independent L4, even for an otherwise draft-only continuation. Ordinary required checks and gates still apply. The original findings retain pins to the continuation assignment, validation/review evidence and results. Another task processing similar material, a changed source version, an unverified draft or a model's `resolved_findings` cannot close them. Retries preserve the same identities and closure evidence. New source versions or a decision to abandon the work require explicit reconciliation; this route does not infer either from text.

Run results and `--status` derive the project-wide open list from the existing maps/reports, including linked continuation IDs. Source handling without a lifecycle link remains visible as a legacy reconciliation requirement. Unrelated assignments continue normally; unfinished conversion within the current assignment remains subject to its acceptance criteria. Project Context's product-scope `deferred` value is separate from unfinished source processing.

## Existing coverage

A producer may return `handling.covered_by` when an examined source fragment is already represented by existing canonical elements. Require exact `artifact_id`, `revision`, and `element_id` on both sides; list all necessary targets. Read those targets before proposing the relation. Do not copy their definitions, return them as editable candidates, or add `derived_from` merely because content agrees: a coverage comparison does not establish historical derivation or business approval.

The processing map owns the proposal. Re-examining the same producer/group/source replaces its earlier proposal; retained CRPs preserve the history. Code resolves the source and target elements, checks their pinned bytes, and records `L3-coverage` in the existing report; target L0-L3 results use normal evidence reuse. Missing/invalid targets cannot complete reuse. L4 is required to confirm coverage, including in an otherwise draft-only assignment. Without passing independent L4, the proposal is not completed reuse; draft allowances cannot waive this condition. Partial coverage, missing context or conflicts remain explicit findings/incomplete checks.

A successful coverage-only conversion may return no new artifacts. Coverage does not approve its targets: specification acceptance still requires their existing current acceptance evidence and applicable gates. A new source or target revision requires a new comparison; exact older pins remain historical evidence. The generated trace catalog has a separate `coverage` collection with a pinned report reference. It renders proposals, including unverified ones; consumers must inspect the report's checks and decisions. Rendering never confirms coverage.

## Inconsistencies and resolution

Compare related source fragments and existing canonical definitions within the analysis scope before combining them. Record contradictions, missing evidence, uncertain ownership, and representation gaps in the work item's existing `report.yaml`. Each finding records `id`, `source_refs`, `target_refs`, `issue`, `affected_operations`, `owner` (or `null`), and `resolution` with status/evidence. References pin versions where available; missing evidence remains explicit. Reuse an existing finding when rediscovered; for a new finding use `F-NNNN` within the work item, starting at `0001` or above the highest recorded number. Map references include its owning work item and ID. If an artifact already owns the question (for example, Use Case `open_issues`), reference it rather than duplicating its text.

An agent may correct a finding within authorized scope when source evidence or an approved precedence rule determines the correction unambiguously. Otherwise, request a human decision to resolve conflicting business meaning, missing authority, or a required scope change. Recency, source count, model confidence, and low risk are not precedence rules.

Apply [Human gates](gates.md) for risk-based decisions and [Verification](verification.md) for blocking, rechecks, and evidence retention. Record the resolution, affected versions, supporting evidence or decision, and required recheck results before closing a finding.

## L3 and coverage evidence

L3 checks unique resolution of pinned artifact/source identities and revisions, content digests, fragment/element existence, and relationship types required by the package. Resolve sources through the processing map and canonical artifacts through their recorded locations. Conflicting identities, a digest mismatch, a known snapshot proving an absent target/element, or an incompatible declared type is `error`; an unavailable required snapshot or unresolved dependency is `incomplete`.

The [L3 executor](../tooling/trace_catalog.py) supports `derived_from` to retained raw sources or exact authorized answers, `invokes` to a valid Use Case, `derived_from` to a Project Context goal element, and `constrained_by` to a Project Context key-constraint element. Other context elements are not interchangeable with goals or constraints. Known invalid canonical targets fail; unknown/unimplemented target packages remain `incomplete`. New package targets are governed by `x-ai-pdlc-targets` in their schemas: L3 resolves the relation to the declared element collections, not merely any matching ID. Stories require canonical requirement links, Gherkin bindings require exact Story AC links, and layout regions require Component links under `x-ai-pdlc-required-links`. Native target conformance gaps remain incomplete. Empty external links yield only an empty L3 scope, not source coverage.

An answer accepted through a question gate uses `artifact_id: <work-item>.<decision-id>` and the SHA-256 digest of the exact decision record as `revision`, without `element_id`. Its content remains in `decisions-gates.yaml`; the report retains the question gate and accepted decision reference. L3 verifies that record, its authority and pinned basis. A reply is source evidence, not specification approval; changed or revoked evidence requires revalidation.

Apply the validation scope and reuse rules in [Template Rules](../templates/TEMPLATE-RULES.md#validation). A new source version does not invalidate a resolvable old pin; mark affected current views/coverage evidence stale and assess the change before updating links or relying on that evidence for the new version.

Resolvable links and accounted-for questions, deferrals, or exclusions do not prove faithful, complete transfer or downstream readiness. Use the comparison below for conversion evidence; L3 remains a check of references.

## Source-to-target comparison

The assigned verifier follows this procedure for the conversion scope as [L4](verification.md#l4-semantic-review). The file adapter collects its evidence; it does not automate the semantic verdict.

1. Read the assignment's source scope, pinned originals, processing map, candidate versions, and relevant decisions. Reconcile the map with the assigned sources; checking only fragments already linked by the producer would miss unlinked material. Record unavailable or unreviewed ranges explicitly.
2. Compare source to target: for each relevant fragment, inspect its candidate elements or canonical definitions and its handling record. Check preservation of meaning, conditions, constraints, and exceptions across split or combined artifacts. Check deferrals/exclusions against the assignment. A finding, deferral, or exclusion accounts for material but does not mean it was transferred.
3. Compare target to source: check each substantive statement in the candidate against pinned evidence or a recorded authorized decision. Check technical metadata against its declared supplier. Record demonstrated transfer defects: unsupported additions, altered meaning, lost content, or silently resolved conflicts. Distinguish them from source gaps faithfully retained as questions. Unavailable evidence leaves the comparison incomplete; it does not prove a defect.
4. Record inspected source/target references, observations, executor, and result in `report.yaml`'s `checks` and evidence. Use existing findings for defects and unresolved questions, and `unfinished` for unreviewed scope. A conclusion covers only the inspected scope; apply [Verification](verification.md) for outcomes, corrections, and completion.

For `records.coverage_claims`, compare the complete assigned source fragment with the listed existing elements, including conditions, exceptions and statement basis. Other content in the broader target document need not originate in this new source. If only part is represented, return incomplete with a source-gap observation; do not confirm full coverage. These existing targets are read-only. Report a false coverage assertion as a defect for the proposing pod to correct.

After correction, repeat affected comparisons. Retain earlier comparison evidence only for demonstrably unchanged content, dependencies, and review criteria, recording its applicability to the returned candidate version.

Persistent records and rebuild inputs are defined in [Working File Layout](WORKING-FILE-LAYOUT.md#projection-vs-workspace). The bounded source-map contract is in [shared schemas](../schemas/README.md); intake and L3 execution are in [tooling](../tooling/README.md).

For Scoped Specification `0.3.0`, `constrained_by` resolves to a stable requirement ID or a bound DMN decision/rule ID. Raw source and human-answer provenance still use `derived_from`. L3 checks target identity, version, package and element; L4 checks applicability and faithful meaning. Optional formula and decision-table execution follows the bounded profiles in [Business Logic](../templates/BUSINESS-LOGIC.md).

### Native business-logic evidence

Optional [FEEL/DMN representations](../templates/BUSINESS-LOGIC.md) preserve the owning metric/requirement ID across representation changes. Independent example IDs and DMN decision/rule bindings carry ordinary pinned source links. Bindings map framework IDs to native XML IDs; consumers reference framework IDs and the owner revision. The revision covers the companion digest. L3, cached evidence, approval inputs, registered Git content and projection manifests include the retained companion bytes. A file/ID resolving correctly does not establish source fidelity; that remains L4.
