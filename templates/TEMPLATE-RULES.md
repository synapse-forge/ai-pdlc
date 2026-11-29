# Template rules

1. Templates are data, not implementation. Contract (schema), skeleton (template), and check (validation) are separated.
2. One shared, template-agnostic validator interprets schema and checks.

## Package

A template package lives at `templates/<artifact-type>/`:

- `template.yaml` | `template.md` — seed instance; the only file copied into a project.
- `schema.yaml` — contract (required).
- `checks.yaml` — semantic rules beyond schema (optional).
- `examples/` — valid and invalid specimens with expected errors (optional).

## Schema

- Schemas are JSON Schema, dialect `$schema: https://json-schema.org/draft/2020-12/schema`.
- `schema.yaml` is the single source of truth for validation.
- `.yaml` artifacts: field-level JSON Schema; set `additionalProperties: false`.
- `.md` artifacts: structural schema — required front-matter keys, required/allowed sections, forbidden markers. No field typing.

## Template

- The template self-describes via a header. Every field is an explicit placeholder; never free prose that survives into the artifact.
- Every artifact shares a minimal envelope header before its family-specific body.
- Envelope header: identity (`artifact_type`, `artifact_id`), template link (`schema_ref`, `template_version`), state (`status`, `revision`, `updated_at`), provenance (`producer`, `author`, `approver`), traceability pins.
- `author` != `approver`.
- Every cross-reference is a version pin; no unversioned input reference.

## Checks

`checks.yaml` expresses semantic rules declaratively, at least: unique IDs, resolved references, consistent class/severity/risk, valid version pins.

## Validation

- Levels: L0 syntax, L1 schema, L2 semantic, L3 traceability.
- L0-L2 ship with the template. L3 is cross-artifact and lives in tooling/trace-catalog.
- Validation is a deterministic precondition, never a human gate.

## Per-family validation

- record_catalog: field schema + unique IDs + resolved references.
- declarative_specification: native spec validation + spec/version pinning + parser round-trip.
- scenario: step/reference integrity + acceptance-criteria-to-spec pin + executable acceptance criteria.
- narrative_record: front-matter conformance + required/allowed sections + forbidden markers + status enum.

## Depth by risk class

- R0: template + schema.
- R1: template + schema + checks.
- R2/R3: template + schema + checks + examples.
- Template and validation changes are work items with a risk class before shipping.

## Template registry

This is the index of reusable templates for the artifacts above, grouped by the
four artifact families defined in `artifacts/template_families.yaml`
(`narrative_record`, `record_catalog`, `scenario`,
`declarative_specification`). A family is a reuse aid only — it does not define
the template or its validation rules.

Template types are seeded here as a guess; the concrete template files and
their content are not yet defined. Until a template materializes, its `Version`
is an initial `0.1.0` placeholder and its `Digest` is unfilled.

| Artifact type | Family | Format | Canonical path(s) | Version | Digest |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Project config | declarative_specification | `.yaml` | `<project>-aipdlc/project.yaml` | 0.1.0 | — |
| Projection manifest | declarative_specification | `.yaml` | `projection/manifest.yaml` | 0.1.0 | — |
| Consultation Request Pack (CRP) | declarative_specification | `.yaml` | `workspace/context-packs/` (data shape TBD) | 0.1.0 | — |
| Merge-Readiness Pack (MRP) | declarative_specification | `.yaml` | `workspace/work-items/WI-NNN-<slug>/deltas/` (data shape TBD) | 0.1.0 | — |
| Artifact inventory | record_catalog | `.yaml` | `projection/artifacts.yaml` | 0.1.0 | — |
| Trace catalog | record_catalog | `.yaml` | `projection/trace-catalog.yaml` | 0.1.0 | — |
| Project knowledge record | record_catalog | `.md` | `projection/project/dependencies.md`, `inventory.md`, `ownership.md`, `repo-links.md`, `system-map.md` | 0.1.0 | — |
| Specification index | record_catalog | `.md` | `projection/specifications/index.md` | 0.1.0 | — |
| Risk register | record_catalog | `.yaml` | `workspace/risks/risk-register.yaml` | 0.1.0 | — |
| Gate decisions | record_catalog | `.yaml` | `workspace/work-items/WI-NNN-<slug>/decisions-gates.yaml` | 0.1.0 | — |
| Release / rollback record | record_catalog | `.yaml` | `workspace/releases/release-records/*`, `rollback-records/*` | 0.1.0 | — |
| Aipdlc README | narrative_record | `.md` | `<project>-aipdlc/README.md` | 0.1.0 | — |
| Architecture index | narrative_record | `.md` | `projection/architecture/index.md` | 0.1.0 | — |
| Architecture decision record | narrative_record | `.md` | `projection/decisions/ADR-NNNN.md` | 0.1.0 | — |
| Work-item report | narrative_record | `.yaml` | `workspace/work-items/WI-NNN-<slug>/report.yaml` | 0.1.0 | — |
| Retrospective | narrative_record | `.md` | `workspace/retrospectives/*` | 0.1.0 | — |
| Work-item description | scenario | `.yaml` | `workspace/work-items/WI-NNN-<slug>/description.yaml` | 0.1.0 | — |