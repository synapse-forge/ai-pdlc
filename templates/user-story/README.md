# User Story + Acceptance Criteria

A bounded implementation slice with observable criteria traced to canonical requirements.

- Type: `user_story`; family: `scoped_specification`; version: `0.1.0`.
- Content owner: requirements. Availability of an agent is separate from availability of this package.
- Basis: [User story template](https://agilealliance.org/glossary/user-story-template/) informs beneficiary/change/value; a sentence formula is not mandatory.
- Boundary: A story does not become a competing requirement owner or a work-item execution report. It references the requirement revision it implements.

## Projection instructions

L4 checks that the change fits one bounded scope, exclusions are clear, each criterion is observable and linked to authoritative behavior/constraints. Do not invent implementation details or convert unresolved source gaps into acceptance criteria.

Preserve IDs across revisions. Body `basis` is the default claim basis; an element-level `basis` overrides it. Keep the source's claim basis; document approval does not turn a hypothesis into evidence. Use `null` plus an exact `open_issues` target for unknown required content; empty lists mean examined and not applicable. Do not copy sample values from the seed.

Every substantive element needs a pinned outgoing trace; one source may support multiple elements and multiple sources may support one element. Reuse an existing canonical definition by reference. Incoming canonical links: `derived_from` to `acceptance_criteria` elements. Exact permitted selectors are in `schema.json` (`x-ai-pdlc-targets`).

## Verification

L0 parses one JSON-compatible YAML document. L1 enforces this closed schema. L2 checks IDs, trace origins, duplicate links, exact unknown/question bindings and the additional rules in `checks.yaml`. L3 resolves retained source fragments and canonical target revisions/types. L4 compares meaning and completeness against the supplied sources, including the package-specific review above. Local success does not approve the document or prove business truth.

Examples: `valid.yaml` expects local pass; `valid-draft.yaml` expects incomplete; `invalid.yaml` expects error (nonexistent trace origin). Example source IDs are synthetic; L3 needs actual retained source snapshots.

See [Template Rules](../TEMPLATE-RULES.md) and [Traceability](../../methodology/traceability.md).

L3 also requires each `acceptance_criteria` element to have at least one applicable canonical link: `invokes` -> `use_case` or `constrained_by` -> `scoped_specification`. Both may be used when applicable. Missing targets remain incomplete; a known wrong target type is an error.

The schema also permits `uses` links to the listed nested definition IDs; refer to `x-ai-pdlc-targets` for the exact collections.
