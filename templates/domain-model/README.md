# Domain Model

Domain concepts, associations, states and invariants independent of storage and UI.

- Type: `domain_model`; family: `catalog`; version: `0.1.0`.
- Content owner: requirements. Availability of an agent is separate from availability of this package.
- Basis: [UML 2.5.1](https://www.omg.org/spec/UML/2.5.1/) informs associations, multiplicities and states. This is a bounded YAML model, not UML/XMI serialization.
- Boundary: Detailed process flows belong to Use Case; storage fields to Data Schema; separately owned business policies to Scoped Specification. Reference existing rules instead of copying.

## Projection instructions

Preserve cardinalities as stated. Do not infer classes from database tables. L4 checks association direction, multiplicities, entity ownership and invariant consistency. State transitions, when material, must be traced to a scenario or explicit rule.

Preserve IDs across revisions. Body `basis` is the default claim basis; an element-level `basis` overrides it. Keep the source's claim basis; document approval does not turn a hypothesis into evidence. Use `null` plus an exact `open_issues` target for unknown required content; empty lists mean examined and not applicable. Do not copy sample values from the seed.

Every substantive element needs a pinned outgoing trace; one source may support multiple elements and multiple sources may support one element. Reuse an existing canonical definition by reference. Incoming canonical links: `uses` to `entities` elements, `relationships` elements, `states` elements or the whole artifact; `constrained_by` to `invariants` elements. Exact permitted selectors are in `schema.json` (`x-ai-pdlc-targets`).

## Verification

L0 parses one JSON-compatible YAML document. L1 enforces this closed schema. L2 checks IDs, trace origins, duplicate links, exact unknown/question bindings and the additional rules in `checks.yaml`. L3 resolves retained source fragments and canonical target revisions/types. L4 compares meaning and completeness against the supplied sources, including the package-specific review above. Local success does not approve the document or prove business truth.

Examples: `valid.yaml` expects local pass; `valid-draft.yaml` expects incomplete; `invalid.yaml` expects error (nonexistent trace origin). Example source IDs are synthetic; L3 needs actual retained source snapshots.

See [Template Rules](../TEMPLATE-RULES.md) and [Traceability](../../methodology/traceability.md).
