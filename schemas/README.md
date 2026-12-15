# Shared schemas

Holds machine-readable contracts for shared records and pod exchanges that are not owned by a template package. Package schemas and checks remain in [templates](../templates/TEMPLATE-RULES.md#package). Link to the owning schema rather than maintaining a copy; record meanings belong to their [artifact descriptions](../artifacts/README.md) and governing rules.

[records.schema.json](records.schema.json), version `0.8.0`, defines the executable documentation-route profile. Select a `$defs` record with [validate_records.py](../tooling/validate_records.py); shared pins/references use `$ref`. This is not a complete project configuration schema. Unknown fields/settings are rejected rather than ignored.

| Record | Existing owner/location |
| --- | --- |
| `project`, `assignment`, `policy`, `authority` | Orchestration input; `project.yaml`, work-item `description.yaml`, and pinned operator-supplied policy/authority files. |
| `risk_register` | Risk Model's existing `workspace/risks/risk-register.yaml`. |
| `map` | Traceability's `workspace/context-packs/maps/source-processing.yaml`. |
| `report`, `decisions` | Verification/Human gates; work-item `report.yaml` and `decisions-gates.yaml`. |
| `request`, `response`, role payloads | CRP between orchestration and an assigned agent. |
| `reasoning_result` | Content-only model return; accepted agent responses pin its retained bytes with `reasoning_ref`. |
| `transaction` | Agent's temporary recoverable application record in work-item `deltas/`; removed after successful application. |
| `projection_manifest` | `projection/manifest.yaml`: format/scope, product, generator, exact input/rule pins and output pins. No timestamp or approval is invented. |
| `projection_inventory` | `projection/artifacts.yaml`: retained source records; canonical artifact references/types/statuses, canonical pins and view pins. All revisions remain explicit. |
| `projection_traces` | `projection/trace-catalog.yaml`: each canonical artifact reference and its unchanged link records. Link fields/validity belong to the artifact package; this envelope also preserves erroneous historical draft links. |

The profile requires explicit operation (`draft_conversion`, `verified_conversion`, or `specification_acceptance`), initial/latest risk decision, permissions, source digests, allowed packages, their producing executors, limits and draft acceptance criteria. Source scope initially lists local paths and expected digests; intake supplies fragment identities. `group.subject` and `group.pod` record tentative semantic classification, not approval.

Risk register `0.2.0` requires `likelihood`, `consequence` and `critical` in each classification decision; `rationale` records assessment facts and evidence references. Risk entries also record `critical`. Record validation rejects classes below the assessed matrix/critical minimum; the controller checks lowering authority and current trigger consistency under the [Risk Model](../risk-model/risk-model.md#scoring). Both tolerance settings must be null because monitoring is not implemented. Legacy registers require explicit evidence-backed completion of these fields, not guessed defaults or automatic migration.

[Project initialization](../tooling/README.md#project-initialization) completes the documented derived fields before applying these contracts. An assignment input with omitted computed fields is not a valid runtime assignment until initialization completes it; no second record schema is introduced.

Policy supplies permitted draft limitations, whether L4 is required, exact Stage 3 gate IDs, extra gates with reviewers/boundaries, and the recorded R0 audit selection/timing/basis. `reviewers` selects named humans whose roles must match pinned authority records. The controller does not derive these settings from source prose. Arbitrary policy expressions, delegated-authority evaluation, and automatic R0 sampling algorithms are not implemented.

An executor declares ID, kind (`manual`, `model`, or synthetic `test`), input token limit, adapter overhead, and a pinned compatible Python counter. The counter reads the exact serialized model input from stdin and returns only `{"input_tokens": <nonnegative integer>}`. Configuration must identify a counter appropriate to the eventual model; no provider or counter is selected by default. A test counter cannot establish production model capacity.

The report adds request/response references, pending/cancelled requests and applicable gate requirements to its existing outputs, checks, findings, unfinished work and decisions. These fields retain progress without duplicating source-to-target relationships. Structural validation does not establish identity, authority, truthful evidence or semantic sufficiency. Local files are operated within a trusted workspace; authentication and a security sandbox are not supplied by these schemas.

The route supports Project Context `0.1.0`, Use Case `0.4.0`, Scoped Specification `0.3.0`, and Glossary, Domain Model, Data Schema, User Story/AC, Idea and Project Risk `0.1.0`, plus Metric `0.2.0`. Profile `0.8.0` retains the package choices and role payloads and permits the updated Metric/Scoped Specification packages; the projection inventory accepts all library types. Other producer pods remain unavailable. Existing Scoped Specification `0.1.0` content requires the explicit migration in [Template Rules](../templates/TEMPLATE-RULES.md#per-family-validation). `scope.artifact_refs` pins read-only canonical dependencies. Requests separate editable `candidates`, read-only `dependencies`, authorized `records.decisions`, and a service-only `inventory_digest`. Findings identify `source_gap` versus `defect` and their owning group. Reports retain `approval_candidates` and, after publication, `accepted` pins; none of these fields grants authority by itself.

Profile `0.5.0` adds explicit editable owners, typed `need` payloads and a separate `limits.context_requests` budget, Requirements context applicability decisions, optional Architecture minimum/readiness evidence, exact review resolutions, retained historical acceptance inputs, and verified `content_commit` records. A model executor must identify `model_profile` (model ID/revision, decoding settings and counter compatibility); manual/test executors make no model reproducibility claim. These are declared configuration, not proof of provider behavior. Older assignments/requests require explicit migration; missing limits or claim basis are not guessed.

`business-logic.schema.json` is the shared optional FEEL/DMN representation contract referenced by explicitly enabled packages. Its fixed local URI is registered by the package validator; it does not enable remote schema fetching. Runtime support and boundaries are specified in [Business Logic](../templates/BUSINESS-LOGIC.md).
