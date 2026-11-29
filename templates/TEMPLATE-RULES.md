# Template rules

1. Templates are data, not implementation. Contract (schema), skeleton (template), and check (validation) are separated.
2. One shared, template-agnostic validator interprets schema and checks.

## Families

- **Scenario** — Structures participants, conditions, ordered steps, branches, and outcomes.
- **Catalog** — A collection of independently identifiable records of one type with stable IDs and typed references.
- **Scoped Specification** — Definition of business policies, calculations, functional or quality requirements, constraints, structures, interfaces.
- **Context & Rationale** — Explains purpose, scope, intent, and reasoning through overviews, guidelines, strategies, decisions, and research notes, with evidence and explicit uncertainty; references canonical definitions rather than redefining them.

## Package

A template package lives at `templates/<artifact-type>/`:

- `template.yaml` | `template.md` — seed instance; the only file copied into a project.
- `schema.json` — contract (required).
- `checks.yaml` — semantic rules beyond schema (optional).
- `examples/` — valid and invalid specimens with expected errors (optional).

## Schema

- Schemas are JSON Schema, dialect `$schema: https://json-schema.org/draft/2020-12/schema`.
- `schema.json` is the single source of truth for validation.
- set `additionalProperties: false`.

## Template

- The template self-describes via a header. Every field is an explicit placeholder; never free prose that survives into the artifact.
- Every artifact shares a minimal envelope header before its family-specific body.
- Envelope header: identity (`artifact_type`, `artifact_id`), template link (`schema_ref`, `template_version`), state (`status`, `revision`, `updated_at`), provenance (`producer`, `author`, `approver`), traceability pins.
- `author` != `approver`.
- Every cross-reference is a version pin; no unversioned input reference.

## Checks

`checks.yaml` expresses semantic rules declaratively, may contain: unique IDs, resolved references, consistent class/severity/risk, valid version pins.

## Validation

- Levels: L0 syntax, L1 schema, L2 semantic, L3 traceability.
- L0-L2 ship with the template. L3 is cross-artifact and lives in tooling/trace-catalog.
- Validation is a deterministic precondition, never a human gate.

## Per-family validation

- catalog: field schema + unique IDs + resolved references.
- scoped_specification: required blocks + stable IDs + resolvable references + verification methods.
- scenario: step/reference integrity + acceptance-criteria-to-spec pin + executable acceptance criteria.
- context_and_rationale: front-matter conformance + required/allowed sections + forbidden markers + status enum.

## Depth by risk class

- R0: template + schema.
- R1: template + schema + checks.
- R2/R3: template + schema + checks + examples.
- Template and validation changes are work items with a risk class before shipping.

## Template registry

This is the prelusive index of reusable templates for the artifacts

Template list intentionally is not full, versions are initial.

| Artifact type | Family | Format | Canonical path(s) | Version | Digest |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Project config | context_and_rationale | `.yaml` | `<project>-aipdlc/project.yaml` | 0.1.0 | — |
| Release / rollback record | catalog | `.yaml` | `workspace/releases/release-records/*`, `rollback-records/*` | 0.1.0 | — |
| Architecture decision record | context_and_rationale | `.md` | `projection/decisions/ADR-NNNN.md` | 0.1.0 | — |
| Work-item report | context_and_rationale | `.yaml` | `workspace/work-items/WI-NNN-<slug>/report.yaml` | 0.1.0 | — |
| Artifact inventory | catalog | `.yaml` | `projection/artifacts.yaml` | 0.1.0 | — |
| Specification index | catalog | `.md` | `projection/specifications/index.md` | 0.1.0 | — |
