# Template rules

1. Templates are data, not implementation. Contract (schema), skeleton (template), and check (validation) are separated.
2. One shared, template-agnostic validator interprets schema and checks.

## Families

Families classify templates by structural kind. Each family defines the shape and validation rules shared by its artifact types. Every template belongs to exactly one family, and a concrete artifact type is a named specialization of that family (for example, Use Case under Scenario).

- **Scenario** (`scenario`) — Structures participants, conditions, ordered steps, branches, and outcomes.
- **Catalog** (`catalog`) — A collection of independently identifiable records of one type with stable IDs and typed references.
- **Scoped Specification** (`scoped_specification`) — Definition of business policies, calculations, functional or quality requirements, constraints, structures, interfaces.
- **Context & Rationale** (`context_and_rationale`) — Explains purpose, scope, intent, and reasoning through overviews, guidelines, strategies, decisions, and research notes, with evidence and explicit uncertainty; references canonical definitions rather than redefining them.
- **State** (`state`) — Machine-written runtime state of a work item: purpose, risk, status, gates, pinned inputs, blockers, escalations, and the transition log. Not a reviewed document; carries a version header instead of the document envelope.

## Package

A template package lives at `templates/<artifact-type>/`:

- `template.yaml` | `template.md` — seed instance; the only file copied into a project.
- `schema.json` — contract (required).
- `checks.yaml` — deterministic rules beyond schema (optional).
- `checks-schema.json` — meta-schema validating `checks.yaml` (required when `checks.yaml` is present).
- `examples/` — valid and invalid specimens with expected errors (optional).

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
- `revision` versions the projection; `template_version` identifies the package version, including schema and checks.
- Update `revision` when the projection changes; migrating to another package version also updates `template_version` and `schema_ref`.
- `author` != `approver`.
- Every cross-document reference pins the target revision; local IDs inherit the containing projection's revision.

## Checks

`checks.yaml` declares deterministic rules beyond the schema, such as ID uniqueness, reference resolution, class/severity/risk consistency against explicit policies, and version-pin validity, where applicable. It is itself validated against the package's `checks-schema.json` before any document is checked.

Template authors define checks; agents generating documents run them unchanged. Each check is an instance of a declared operation with an ID, a short description, and explicit parameters. The operation vocabulary is closed: authors may only compose declared operations, each with a documented signature, over collections grounded in the template's schema. The shared validator rejects any unknown operation, parameter, selector, or collection before checking a document; unsupported rules fail closed, so checks cannot be invented ad hoc. Test new or changed checks on valid and invalid examples; publish changes in a new package version.

## Validation

- Levels: L0 syntax, L1 schema, L2 deterministic consistency checks, L3 cross-artifact traceability. Semantic review (L4) will be introduced later.
- L0-L2 ship with the template. L3 lives in tooling/trace-catalog.
- L0-L3 are deterministic preconditions; they do not replace required human gates.

## Per-family validation

- catalog: field schema + unique IDs + resolved references.
- scoped_specification: required blocks + stable IDs + resolvable references + verification methods.
- scenario: step/reference integrity.
- context_and_rationale: front-matter conformance + required/allowed sections + forbidden markers + status enum.

These lines name only family-level expectations. Artifact-type-specific rules are declared in that template's `checks.yaml`, which is the single source of truth for its checks.

Acceptance Criteria belong to the User Story template. Each criterion has a stable ID and references the canonical requirements it verifies. Gherkin scenarios reference the corresponding criterion IDs.

## Template validation depth

Each template package ships a validation depth, chosen for the package and recorded there:

| Depth | Ships | Use when |
| :--- | :--- | :--- |
| minimal | `template` + `schema.json` | the artifact carries no consistency rules beyond structure |
| standard | minimal + `checks.yaml` (+ `checks-schema.json`) | the normal case |
| full | standard + `examples/` | the artifact gates high-risk work, or a defect has wide blast radius |

Depth is a property of the template package, set by two inputs:

1. the risk of the artifacts the template governs, and
2. the blast radius of a defect in the template or the shared validator.

Changes to the shared validator affect every template at once, so they are treated as high blast radius regardless of the template being edited. Creating or changing a template, its checks, or its schema is itself work and carries a risk class before it ships.

## Template registry

This is the prelusive index of reusable templates for the artifacts

Template list intentionally is not full, versions are initial.

| Artifact type | Family | Format | Canonical path(s) | Version | Digest |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Project config | context_and_rationale | `.yaml` | `<project>-aipdlc/project.yaml` | 0.1.0 | — |
| Release / rollback record | catalog | `.yaml` | `workspace/releases/release-records/*`, `rollback-records/*` | 0.1.0 | — |
| Architecture decision record | context_and_rationale | `.md` | `projection/decisions/ADR-NNNN.md` | 0.1.0 | — |
| Work-item report | context_and_rationale | `.yaml` | `workspace/work-items/WI-NNN-<slug>/report.yaml` | 0.1.0 | — |
| Work-item state | state | `.yaml` | `workspace/work-items/WI-NNN-<slug>/state.yaml` | 0.1.0 | — |
| Artifact inventory | catalog | `.yaml` | `projection/artifacts.yaml` | 0.1.0 | — |
| Specification index | catalog | `.md` | `projection/specifications/index.md` | 0.1.0 | — |
