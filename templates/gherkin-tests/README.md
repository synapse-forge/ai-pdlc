# Gherkin Tests

Native behavior scenarios linked to acceptance criteria and canonical requirements.

- Type: `gherkin_tests`; family: `scenario`; version: `0.1.0`.
- Content owner: testing. Availability of an agent is separate from availability of this package.
- Basis: [Gherkin reference](https://cucumber.io/docs/gherkin/reference/); official Python parser/compiler gherkin-official 29.0.0, MIT, no runtime dependencies. Newer releases introduce a non-MIT dependency and are not silently substituted.
- Boundary: Parser/compiler success does not execute step definitions or establish that a requirement is satisfied. Test execution evidence is produced later by the Testing Pod.

## Projection instructions

Keep the .feature text in content. Each Scenario/Outline has exactly one stable binding tag; tag identity survives reordering and title changes. The binding ID owns pinned derived_from links to exact acceptance criteria. L4 checks observable assertions, source coverage, edge cases and independence from implementation. Do not claim test execution during document projection.

Preserve IDs across revisions. Body `basis` is the default claim basis; an element-level `basis` overrides it. Keep the source's claim basis; document approval does not turn a hypothesis into evidence. Use `null` plus an exact `open_issues` target for unknown required content; empty lists mean examined and not applicable. Do not copy sample values from the seed.

Every substantive element needs a pinned outgoing trace; one source may support multiple elements and multiple sources may support one element. Reuse an existing canonical definition by reference. Incoming canonical links: `uses` to `bindings` elements or the whole artifact. Exact permitted selectors are in `schema.json` (`x-ai-pdlc-targets`).

## Verification

L0 parses one JSON-compatible YAML document. L1 enforces this closed schema. L2 checks IDs, trace origins, duplicate links, exact unknown/question bindings and the additional rules in `checks.yaml`. L3 resolves retained source fragments and canonical target revisions/types. L4 compares meaning and completeness against the supplied sources, including the package-specific review above. Local success does not approve the document or prove business truth.

Examples: `valid.yaml` expects local pass; `valid-draft.yaml` expects incomplete; `invalid.yaml` expects error (nonexistent trace origin). Example source IDs are synthetic; L3 needs actual retained source snapshots.

See [Template Rules](../TEMPLATE-RULES.md) and [Traceability](../../methodology/traceability.md).

L3 also requires each `bindings` element to link to `derived_from` -> `user_story`. Missing targets remain incomplete; a known wrong target type is an error.
