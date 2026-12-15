# User Journey

Ordered user experience across touchpoints, linked to underlying system scenarios.

- Type: `user_journey`; family: `scenario`; version: `0.1.0`.
- Content owner: ui-ux-design. Availability of an agent is separate from availability of this package.
- Basis: [Journey Mapping 101](https://www.nngroup.com/articles/journey-mapping-101/) informs actor, scenario, phases and experience. This profile does not invent emotions or research evidence.
- Boundary: Do not duplicate detailed Use Case steps or imply that a proposed experience was observed. Multiple Use Cases can support one stage.

## Projection instructions

Stage order is explicit in the array; stable IDs preserve traces when order changes. L4 checks continuity from starting condition to outcome, relevant failure experience, touchpoints and evidence. Known pain points are included; unavailable research stays a question, not invented user sentiment.

Preserve IDs across revisions. Body `basis` is the default claim basis; an element-level `basis` overrides it. Keep the source's claim basis; document approval does not turn a hypothesis into evidence. Use `null` plus an exact `open_issues` target for unknown required content; empty lists mean examined and not applicable. Do not copy sample values from the seed.

Every substantive element needs a pinned outgoing trace; one source may support multiple elements and multiple sources may support one element. Reuse an existing canonical definition by reference. Incoming canonical links: `derived_from` to `stages` elements; `uses` to `stages` elements or the whole artifact. Exact permitted selectors are in `schema.json` (`x-ai-pdlc-targets`).

## Verification

L0 parses one JSON-compatible YAML document. L1 enforces this closed schema. L2 checks IDs, trace origins, duplicate links, exact unknown/question bindings and the additional rules in `checks.yaml`. L3 resolves retained source fragments and canonical target revisions/types. L4 compares meaning and completeness against the supplied sources, including the package-specific review above. Local success does not approve the document or prove business truth.

Examples: `valid.yaml` expects local pass; `valid-draft.yaml` expects incomplete; `invalid.yaml` expects error (nonexistent trace origin). Example source IDs are synthetic; L3 needs actual retained source snapshots.

See [Template Rules](../TEMPLATE-RULES.md) and [Traceability](../../methodology/traceability.md).
