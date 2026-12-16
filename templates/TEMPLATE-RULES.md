# Template rules

1. Templates are data, not implementation. Contract (schema), skeleton (template), and check (validation) are separated.
2. One shared, template-agnostic validator interprets schema and checks.

## Families

Families classify templates by structural kind and define validation obligations for package authors under [Per-family validation](#per-family-validation). Every template belongs to exactly one family, and a concrete artifact type is a named specialization of that family (for example, Use Case under Scenario). The selected package implements these obligations; the family label does not load additional checks.

- **Scenario** (`scenario`) — Structures participants, conditions, ordered steps, branches, and outcomes.
- **Catalog** (`catalog`) — A collection of independently identifiable records of one type with stable IDs and typed references.
- **Scoped Specification** (`scoped_specification`) — Definition of business policies, calculations, functional or quality requirements, constraints, structures, interfaces.
- **Context & Rationale** (`context_and_rationale`) — Explains purpose, scope, intent, and reasoning through overviews, guidelines, strategies, decisions, and research notes, with evidence and explicit uncertainty; references canonical definitions rather than redefining them.

## Package

A template package lives at `templates/<artifact-type>/`:

- `template.yaml` | `template.md` — seed instance; the only file copied into a project.
- `schema.json` — contract (required).
- `checks.yaml` — deterministic rules beyond schema; required by the current executable profile.
- `checks-schema.json` — meta-schema validating `checks.yaml`; required by the current executable profile.
- `examples/` — valid and invalid specimens with expected results; required as specified under [Package validation](#package-validation).

## Schema

- Schemas are JSON Schema, dialect `$schema: https://json-schema.org/draft/2020-12/schema`.
- `schema.json` is the single source of truth for structural validation.
- set `additionalProperties: false`.

## Template

- The template self-describes via a header. Every field is an explicit placeholder; never free prose that survives into the artifact.
- Every artifact shares a minimal envelope header before its family-specific body.
- Envelope header: identity (`artifact_type`, `artifact_id`, `family`), ownership (`product`, `title`, `description`), template link (`schema_ref`, `template_version`), state (`status`, `revision`, `updated_at`), provenance (`producer`, `author`, `approver`), traceability pins.
- `family` is the machine identifier of the template's family: `scenario`, `catalog`, `scoped_specification`, or `context_and_rationale`.
- `product` names the owning project, product, or reusable library; `artifact_id` is unique within `product`. `title` is the human-readable title; `description` states concise purpose and authoritative scope.
- `status` is the document review state (`draft`, `approved`, `deprecated`); lifecycle and archival are registry concerns, not a header axis.
- `revision` versions the canonical artifact; `template_version` identifies the package version, including schema and checks.
- Update `revision` when the canonical artifact changes; migrating to another package version also updates `template_version` and `schema_ref`.
- `author` != `approver`.
- Every cross-document reference pins the target revision; local IDs inherit the containing artifact's revision.

Canonical artifacts and their rebuildable views follow [Working File Layout](../methodology/WORKING-FILE-LAYOUT.md#projection-vs-workspace).

## Identity and revision

- The producing pod preserves existing artifact and local element IDs across edits, moves, and retries. New definitions receive new IDs; deleted IDs are not reassigned. Array positions are not identities.
- For a new artifact without an assigned ID, use `ART-NNNN`, the next unused sequence within `product`; for a new local element, use `E-NNNN` within the artifact. Start at `0001` or above the highest retained number, check uniqueness in the relevant scope, and persist the IDs before handoff. Preserve established project/package conventions when present; never silently rename a conflicting existing ID.
- Unless the owner/project has a recorded versioning rule, new artifacts start at revision `'1'`; changed content receives the next unused numeric revision for that artifact before handoff. Unchanged retries retain the revision; the same ID/revision must not identify different content. For existing nonnumeric revisions without a recorded rule, clarify before changing the artifact. Retain the exact version under [Version control](../methodology/workflow.md#version-control); a revision label alone does not preserve content.

## Checks

`checks.yaml` declares deterministic rules beyond the schema, such as ID uniqueness, reference resolution, class/severity/risk consistency against explicit policies, and version-pin validity, where applicable. It is itself validated against the package's `checks-schema.json` before any document is checked.

Template authors define checks; agents generating documents run them unchanged. Each check is an instance of a declared operation with an ID, a short description, and explicit parameters. The operation vocabulary is closed: authors may only compose declared operations, each with a documented signature, over collections grounded in the template's schema. Before checking a document, the shared validator requires unique check IDs and a definition for every invoked operation, and rejects any unknown operation, parameter, selector, or collection. A configuration failure stops document checks; unsupported rules fail closed, so checks cannot be invented ad hoc. Test new or changed checks on valid and invalid examples; publish changes in a new package version.

## Validation

- Levels and executors:

| Level | Checked condition / example | Executor |
| --- | --- | --- |
| L0 | Parseable syntax; reject duplicate YAML keys. | `tooling/validate_artifact.py` |
| L1 | Package structure/types; reject a missing required flow. | Same executor, package `schema.json`. |
| L2 | Local consistency; detect a branch referring to an absent step. | Same executor, package `checks.yaml`. |
| L3 | Pinned external references; detect a changed source digest or absent fragment. | `tooling/trace_catalog.py`, [Traceability](../methodology/traceability.md#l3-and-coverage-evidence). |
| L4 | Meaning and sufficiency for the requested outcome; detect a lost condition or unsupported claim. | Assigned verifier under [Verification](../methodology/verification.md#l4-semantic-review), through the bounded file adapter. |

- L0-L2 rules ship with the template package. L3 is shared tooling; L4 is evidence-backed reasoning, not a deterministic linter or a new template package.
- L0-L3 are deterministic checks; required outcomes for draft return and specification acceptance follow [Verification](../methodology/verification.md#completing-a-conversion-task). They do not replace required human gates under the [risk model](../risk-model/risk-model.md#checks-and-human-gates).

Verify package configuration first. Run L0, then L1; L2 and L3 require both to pass. Record why any level is not applicable.

| Change | Local validation | External validation (L3) |
| :--- | :--- | :--- |
| New document | L0, L1, all declared L2 checks on the whole artifact. | All required external references, including source references. |
| Changed document, including cosmetic edits | Same as a new document. | Affected references and dependencies; reuse other results only under the rule below. |
| Changed external reference or dependency | Revalidate any changed local artifact as above. | Recheck affected relationships. A newer target revision does not itself invalidate a resolvable pinned reference. |
| Changed package or validator | Verify the package as below; revalidate adopting documents at affected levels. Migrated documents follow the changed-document row. | Recheck affected references or relationship rules. |

Reuse L3 or package verification only when checked inputs (including resolved target revisions/content), rules, and validator version/configuration are demonstrably unchanged. Preserve the original result; link its evidence to the current artifact version and record the basis for input equality. Otherwise, rerun the applicable checks.

An unchanged retry may also reuse its exact L0-L2 report when artifact bytes, package, executor and dependency versions match. The current controller rechecks complete affected artifacts/references when equality cannot be established; it does not infer a smaller affected scope from model judgment. L4 is required for verified conversion or specification acceptance, or by assignment/policy. A draft-only task may omit L4; record the omission. Confirming [existing coverage](../methodology/traceability.md#existing-coverage) or closing [deferred processing](../methodology/traceability.md#deferred-processing) requires independent semantic comparison before completion. Risk changes gates/evidence requirements, not the meaning or numbering of levels.

Apply [Verification](../methodology/verification.md) for result handling, continuation conditions, and evidence recording.

## Per-family validation

Package authors implement the following obligations at the package's actual field paths. They are instructions for package design/review, not an additional validation level or an executable family profile.

| Family | Structure (L1) | Local consistency (L2) |
| --- | --- | --- |
| `scenario` | Define participants, starting conditions, ordered steps and outcomes, with ID fields for referenced elements. Declare how branches and endings are represented when supported. | Check ID uniqueness and local participant, step and outcome references. For represented branches/returns, check their targets and reachability from the entry flow. Cycles alone are not errors. |
| `catalog` | Define the record schema, required fields and record IDs; declare the scope of ID uniqueness and the types of references. | Check ID uniqueness in that scope and resolution of local references to the declared record types. Do not equate different IDs merely because their names match. |
| `scoped_specification` | Define scope, required blocks and ID fields for independently referenced definitions. For artifact types expressing requirements, require a verification method for each requirement. | Check ID uniqueness, local references and consistency constraints explicitly declared by the package. Do not infer business constraints from the family name. |
| `context_and_rationale` | Define the header/front matter and required/allowed sections for purpose, scope and rationale. Declare where source evidence and uncertainty are recorded. | Check local citation/definition references when the package supports them; external references belong to L3. A prose document with no extra local constraints need not have L2 rules. |

The common header/status, reserved seed markers, identity and revision rules apply to every family. Packages define how unknowns are represented and linked to unresolved questions; missing information must not be filled with invented facts. L3 resolves pinned external references under [Traceability](../methodology/traceability.md#l3-and-coverage-evidence). When required by the operation, L4 checks source fidelity, contradictions and sufficiency under [Verification](../methodology/verification.md#l4-semantic-review); structural conformance does not establish those properties.

During package review, identify the schema paths/check IDs implementing applicable obligations in the existing work-item evidence. State why conditional obligations do not apply (for example, no branching in that artifact type). Use valid/invalid examples for changed deterministic rules. An applicable rule with no implementation is a coverage gap, not a pass. Producing agents run the selected package unchanged and report gaps; they do not invent missing checks or copy Use Case fields into another artifact type.

Current tooling checks family membership and the YAML seed marker, then executes the package's declared rules. It does not automatically verify coverage of this table or inherit checks across packages. Implemented packages are listed in the registry below.

Acceptance Criteria belong to the User Story template. Each criterion has a stable ID and references the canonical requirements it verifies. Gherkin scenarios reference the corresponding criterion IDs.

Use Case `basis` records the default claim basis; actor/statement/step/alternative overrides preserve mixed sources. A null basis requires an exact open issue. This axis is independent of header review status. L4 checks evidence for the selected basis; code cannot infer whether a source is authoritative.

Scoped Specification `0.3.0` is a subject-independent contract for a bounded set of requirements, rules or constraints. It retains scope, exclusions, stable IDs, claim basis, applicability, verification and evidence. The [Requirements selection rule](../pod-definitions/requirements/README.md#actions) gives existing owners and suitable specialized packages priority; this package is not a single store for all unmatched content.

Each requirement has `verification.method` (`test`, `analysis`, `inspection`, or `demonstration`) and `verification.expected_result` (the observable outcome or decision criterion, including necessary conditions). Unknown values are `null` with exact open-issue paths. L1 enforces the structure, L2 checks documented unknowns, and L4 assesses objective verifiability and source support; populated fields alone do not prove sufficiency. No mandatory subject-category classification is used.

Requirement `text` may use the optional shared FEEL/DMN representation described in [Business Logic](BUSINESS-LOGIC.md); native interface/data contracts and other structured representations remain unsupported by this package. Unsupported representations remain explicit gaps; do not flatten them into prose that loses meaning or checks. Migrating `0.1.0` requires a new artifact revision: remove `kind`, split verification using available evidence, and retain unknowns as questions rather than inventing a method or criterion. Retained historical revisions are not rewritten.

## Package validation

- Use `checks.yaml` for consistency rules beyond schema; do not duplicate schema constraints. The current executor requires both checks files. Require valid and invalid examples for new or changed validation rules, artifacts gating R2 or R3 work, or where a defect would have wide blast radius. Assess both the risk of governed artifacts and the blast radius of a package or shared-validator defect.
- For a new or changed package, validate schemas against their dialect and check configuration. Check seed fields and required slots against the schema, and package version/reference consistency; use instantiated examples for placeholder values. Run examples at their declared levels against expected outcomes.
- Family membership must be unconditional: the schema requires an object `header` and its `family`, fixed by one supported `const`. Direct declarations, local `$ref` and `allOf` are supported; a declaration only inside an optional alternative is insufficient. The current YAML preflight requires `template.yaml` to use the matching explicit marker, such as `family: '{{scenario}}'`. Markdown seed validation is not implemented.
- For a changed shared validator, verify packages using affected functionality; if that set is unknown, include all supported packages.
- Reuse unchanged package verification under the rule above; do not rerun examples for each new document. Existing documents retain their pinned package version until migrated.

Package and shared-validator changes carry their own risk class before release. Shared-validator changes are high blast radius regardless of the template being edited.

## Template registry

Packages are optional per project and authorized per assignment. Every package has local schema/checks, examples and explicit trace target rules. Package availability does not imply an implemented producing agent or successful L4 review. New packages are version `0.1.0` unless listed otherwise.

| Package | Family | Producing route |
| --- | --- | --- |
| [Use Case](use-case/schema.json) 0.4.0 | `scenario` | requirements |
| [Project Context](project-context/schema.json) 0.1.0 | `context_and_rationale` | product-strategy |
| [Scoped Specification](scoped-specification/schema.json) 0.3.0 | `scoped_specification` | requirements |
| [Glossary](glossary/README.md) 0.1.0 | `catalog` | requirements |
| [Domain Model](domain-model/README.md) 0.1.0 | `catalog` | requirements |
| [Metric](metric/README.md) 0.2.0 | `catalog` | product-strategy |
| [Idea](idea/README.md) 0.1.0 | `catalog` | product-strategy |
| [Project Risk / Validation](project-risk/README.md) 0.1.0 | `catalog` | product-strategy |
| [User Journey](user-journey/README.md) 0.1.0 | `scenario` | Producer not implemented |
| [Data Schema](data-schema/README.md) 0.1.0 | `catalog` | requirements |
| [Interface Contract](interface-contract/README.md) 0.1.0 | `catalog` | Producer not implemented; native conformance incomplete |
| [Architecture Specification](architecture-specification/README.md) 0.1.0 | `catalog` | Producer not implemented |
| [Architecture Decision Record](architecture-decision/README.md) 0.1.0 | `context_and_rationale` | Producer not implemented |
| [Design Tokens](design-tokens/README.md) 0.1.0 | `catalog` | Producer not implemented; native conformance incomplete |
| [Tone Guide](tone-guide/README.md) 0.1.0 | `context_and_rationale` | Producer not implemented |
| [Narrative Guide](narrative-guide/README.md) 0.1.0 | `context_and_rationale` | Producer not implemented |
| [System Message](system-message/README.md) 0.1.0 | `catalog` | Producer not implemented |
| [Notification](notification/README.md) 0.1.0 | `catalog` | Producer not implemented |
| [UI Component](ui-component/README.md) 0.1.0 | `catalog` | Producer not implemented |
| [UI Layout](ui-layout/README.md) 0.1.0 | `catalog` | Producer not implemented |
| [Navigation Specification](navigation-specification/README.md) 0.1.0 | `catalog` | Producer not implemented |
| [User Story + Acceptance Criteria](user-story/README.md) 0.1.0 | `scoped_specification` | requirements |
| [Gherkin Tests](gherkin-tests/README.md) 0.1.0 | `scenario` | Producer not implemented |
| [Roadmap / Delivery Plan](delivery-plan/README.md) 0.1.0 | `catalog` | Producer not implemented |
| [Release / Rollback Record](release-record/README.md) 0.1.0 | `catalog` | Producer not implemented |

The following project records already use shared contracts or generators. They are not selectable source-conversion template packages; their owning definitions govern creation and validation.

| Implemented record | Project path | Contract / generator |
| :--- | :--- | :--- |
| Project config | `project.yaml` | `project` in [Shared schemas](../schemas/README.md); [initializer](../tooling/README.md#project-initialization). |
| Work-item report | `workspace/work-items/WI-NNN-<slug>/report.yaml` | `report` in [Shared schemas](../schemas/README.md); [Verification](../methodology/verification.md#work-item-report). |
| Artifact inventory | `projection/artifacts.yaml` | `projection_inventory` in [Shared schemas](../schemas/README.md); [view generator](../tooling/README.md#projection-generation). |
| Specification index | `projection/specifications/index.md` | Markdown generated by the [view generator](../tooling/README.md#projection-generation) from retained canonical package revisions. |

ADR and Release/Rollback now have packages above, but their producers and operational execution are not implemented. Canonical documents use `workspace/artifacts/<package>/`; `projection/specifications/<package>/` is rebuildable. Release execution logs may later use `workspace/releases/`; they do not duplicate the canonical record. Existing illustrative folders are not migrated automatically.

## Native content and typed links

Native packages keep `content` as unchanged native text inside the versioned artifact envelope: JSON for JSON Schema/OpenAPI/AsyncAPI/DTCG, or Gherkin feature text. Framework metadata never enters the native syntax. `bindings` give stable element IDs an RFC 6901 pointer (JSON) or a unique scenario tag (Gherkin). An empty JSON pointer binds the whole native document. Changing a locator preserves its ID only when the logical element is unchanged. The view generator exports this text verbatim for native tools; it does not produce a second editable definition.

Checks profile `/0.4` adds scoped/composite-key uniqueness, acyclic dependencies and native-document validation. Data Schema validates Draft 2020-12 structure and local pointer references; unsupported resource resolution is incomplete. Gherkin uses the pinned official parser/compiler; step execution is separate. Interface Contract and Design Tokens preserve native content and check version/bindings, but full standard conformance remains incomplete. Neither a model verdict nor envelope conformance can substitute for the missing native validator.

`x-ai-pdlc-targets` in each new package schema declares allowed incoming relations and target-ID selectors. L3 resolves the exact target snapshot and checks those selectors; unknown target types are never implicitly accepted. `x-ai-pdlc-required-links` declares mandatory source-element relations/target types for stories, tests and layout composition. Missing required dependencies are incomplete. A known incompatible relation or target is an error. Semantic support still belongs to L4.

FEEL and DMN remain optional shared representation/validation capabilities, not pods or mandatory document types. They are not intrinsically restricted to Metric or Scoped Specification: support must be declared by the owning package and a pinned validator. Metric 0.2.0 and Scoped Specification 0.3.0 use the bounded shared S-FEEL/DMN 1.1 profile in [Business Logic](BUSINESS-LOGIC.md), with local runtime checks, immutable DMN companions and explicit unsupported results. Checks `/0.5` adds `business_logic`; the only additional schema resource is the pinned local `urn:ai-pdlc:business-logic:0.1.0`. Arbitrary remote schema retrieval remains forbidden. Changing from the preceding package version requires a new revision; existing IDs and historical bytes are retained.
