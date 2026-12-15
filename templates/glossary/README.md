# Glossary

Canonical meanings and permitted names within an explicit domain scope.

- Type: `glossary`; family: `catalog`; version: `0.1.0`.
- Content owner: requirements. Availability of an agent is separate from availability of this package.
- Basis: [W3C SKOS Reference](https://www.w3.org/TR/skos-reference/) supplies concepts, preferred/alternate labels and definitions. This minimal YAML profile is not RDF/SKOS conformance.
- Boundary: Do not encode process behavior, database fields or business rules as definitions. Homonyms in different scopes are not automatically duplicates.

## Projection instructions

One term ID denotes one meaning. Group translations as labels of that meaning; one preferred label per language. Preserve distinct meanings even when spelling matches. L4 checks synonym equivalence and scope; language tags are preserved, not inferred.

Preserve IDs across revisions. Body `basis` is the default claim basis; an element-level `basis` overrides it. Keep the source's claim basis; document approval does not turn a hypothesis into evidence. Use `null` plus an exact `open_issues` target for unknown required content; empty lists mean examined and not applicable. Do not copy sample values from the seed.

Every substantive element needs a pinned outgoing trace; one source may support multiple elements and multiple sources may support one element. Reuse an existing canonical definition by reference. Incoming canonical links: `uses` to `terms` elements or the whole artifact. Exact permitted selectors are in `schema.json` (`x-ai-pdlc-targets`).

## Verification

L0 parses one JSON-compatible YAML document. L1 enforces this closed schema. L2 checks IDs, trace origins, duplicate links, exact unknown/question bindings and the additional rules in `checks.yaml`. L3 resolves retained source fragments and canonical target revisions/types. L4 compares meaning and completeness against the supplied sources, including the package-specific review above. Local success does not approve the document or prove business truth.

Examples: `valid.yaml` expects local pass; `valid-draft.yaml` expects incomplete; `invalid.yaml` expects error (nonexistent trace origin). Example source IDs are synthetic; L3 needs actual retained source snapshots.

See [Template Rules](../TEMPLATE-RULES.md) and [Traceability](../../methodology/traceability.md).
