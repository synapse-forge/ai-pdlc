# UI Layout

Composition and responsive placement of referenced UI components.

- Type: `ui_layout`; family: `catalog`; version: `0.1.0`.
- Content owner: ui-ux-design. Availability of an agent is separate from availability of this package.
- Basis: Framework contract; platform layout systems remain implementation choices.
- Boundary: Regions describe composition, not duplicate component definitions. Route/access logic belongs to Navigation Specification.

## Projection instructions

L4 checks content hierarchy, responsive behavior, reading/focus order and completeness of component references. A region can contain several components, each with a pinned uses link. Unknown breakpoints remain questions.

Preserve IDs across revisions. Body `basis` is the default claim basis; an element-level `basis` overrides it. Keep the source's claim basis; document approval does not turn a hypothesis into evidence. Use `null` plus an exact `open_issues` target for unknown required content; empty lists mean examined and not applicable. Do not copy sample values from the seed.

Every substantive element needs a pinned outgoing trace; one source may support multiple elements and multiple sources may support one element. Reuse an existing canonical definition by reference. Incoming canonical links: `uses` to `layouts` elements or the whole artifact. Exact permitted selectors are in `schema.json` (`x-ai-pdlc-targets`).

## Verification

L0 parses one JSON-compatible YAML document. L1 enforces this closed schema. L2 checks IDs, trace origins, duplicate links, exact unknown/question bindings and the additional rules in `checks.yaml`. L3 resolves retained source fragments and canonical target revisions/types. L4 compares meaning and completeness against the supplied sources, including the package-specific review above. Local success does not approve the document or prove business truth.

Examples: `valid.yaml` expects local pass; `valid-draft.yaml` expects incomplete; `invalid.yaml` expects error (nonexistent trace origin). Example source IDs are synthetic; L3 needs actual retained source snapshots.

See [Template Rules](../TEMPLATE-RULES.md) and [Traceability](../../methodology/traceability.md).

L3 also requires each `layouts[*].regions` element to link to `uses` -> `ui_component`. Missing targets remain incomplete; a known wrong target type is an error.

The schema also permits `uses` links to the listed nested definition IDs; refer to `x-ai-pdlc-targets` for the exact collections.
