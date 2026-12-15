# Architecture Decision Record

Decision context, considered options and consequences with retained revision history.

- Type: `architecture_decision`; family: `context_and_rationale`; version: `0.1.0`.
- Content owner: architecture. Availability of an agent is separate from availability of this package.
- Basis: Framework contract using the established ADR context/decision/consequences pattern; no external template is copied.
- Boundary: Decision state records source business/design disposition; header status records framework review. Neither bypasses gates. Superseding decisions retain links to the old revision.

## Projection instructions

Record options actually considered; do not invent alternatives for appearance. L4 checks tradeoffs, evidence for constraints, authority and downstream effects. A proposed choice is not an approved baseline.

Preserve IDs across revisions. Body `basis` is the default claim basis; an element-level `basis` overrides it. Keep the source's claim basis; document approval does not turn a hypothesis into evidence. Use `null` plus an exact `open_issues` target for unknown required content; empty lists mean examined and not applicable. Do not copy sample values from the seed.

Every substantive element needs a pinned outgoing trace; one source may support multiple elements and multiple sources may support one element. Reuse an existing canonical definition by reference. Incoming canonical links: `uses` to `options` elements or the whole artifact; `derived_from` to `options` elements. Exact permitted selectors are in `schema.json` (`x-ai-pdlc-targets`).

## Verification

L0 parses one JSON-compatible YAML document. L1 enforces this closed schema. L2 checks IDs, trace origins, duplicate links, exact unknown/question bindings and the additional rules in `checks.yaml`. L3 resolves retained source fragments and canonical target revisions/types. L4 compares meaning and completeness against the supplied sources, including the package-specific review above. Local success does not approve the document or prove business truth.

Examples: `valid.yaml` expects local pass; `valid-draft.yaml` expects incomplete; `invalid.yaml` expects error (nonexistent trace origin). Example source IDs are synthetic; L3 needs actual retained source snapshots.

See [Template Rules](../TEMPLATE-RULES.md) and [Traceability](../../methodology/traceability.md).
