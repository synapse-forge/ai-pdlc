# Data Schema

Native structural data contract with stable trace bindings.

- Type: `data_schema`; family: `catalog`; version: `0.1.0`.
- Content owner: requirements. Availability of an agent is separate from availability of this package.
- Basis: [JSON Schema Draft 2020-12](https://json-schema.org/draft/2020-12), validated by the pinned jsonschema dependency.
- Boundary: Business rules requiring external context remain at their canonical owner. Schema validity does not prove compatibility, data quality or migration safety.

## Projection instructions

content retains a standalone JSON Schema as JSON text, without framework fields. bindings map stable IDs to RFC 6901 JSON Pointers. Local refs are checked; external resources, named anchors, nested resources and dynamic/vocabulary resolution return incomplete until supported. L4 checks field meaning, requiredness, nullability and constraints against evidence.

Preserve IDs across revisions. Body `basis` is the default claim basis; an element-level `basis` overrides it. Keep the source's claim basis; document approval does not turn a hypothesis into evidence. Use `null` plus an exact `open_issues` target for unknown required content; empty lists mean examined and not applicable. Do not copy sample values from the seed.

Every substantive element needs a pinned outgoing trace; one source may support multiple elements and multiple sources may support one element. Reuse an existing canonical definition by reference. Incoming canonical links: `uses` to `bindings` elements or the whole artifact. Exact permitted selectors are in `schema.json` (`x-ai-pdlc-targets`).

## Verification

L0 parses one JSON-compatible YAML document. L1 enforces this closed schema. L2 checks IDs, trace origins, duplicate links, exact unknown/question bindings and the additional rules in `checks.yaml`. L3 resolves retained source fragments and canonical target revisions/types. L4 compares meaning and completeness against the supplied sources, including the package-specific review above. Local success does not approve the document or prove business truth.

Examples: `valid.yaml` expects local pass; `valid-draft.yaml` expects incomplete; `invalid.yaml` expects error (nonexistent trace origin). Example source IDs are synthetic; L3 needs actual retained source snapshots.

See [Template Rules](../TEMPLATE-RULES.md) and [Traceability](../../methodology/traceability.md).
