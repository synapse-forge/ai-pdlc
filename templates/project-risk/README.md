# Project Risk / Validation

Project risks and testable assumptions with their assessment, response and validation evidence.

- Type: `project_risk`; family: `catalog`; version: `0.1.0`.
- Content owner: product-strategy. Availability of an agent is separate from availability of this package.
- Basis: Framework contract. Assessment scales and thresholds are project-specific and must be stated, not inferred.
- Boundary: This is not the work-item governance risk register. R0-R3 and Human Gates are evaluated separately for authorized actions.

## Projection instructions

L4 checks the assessment basis, exposure, response ownership and evidence for any closed or accepted risk. No validation yet is a known state, not a passed result. A testable assumption remains a hypothesis until evidence supports a change. Quantitative scores require their scale and evidence in assessment.

Preserve IDs across revisions. Body `basis` is the default claim basis; an element-level `basis` overrides it. Keep the source's claim basis; document approval does not turn a hypothesis into evidence. Use `null` plus an exact `open_issues` target for unknown required content; empty lists mean examined and not applicable. Do not copy sample values from the seed.

Every substantive element needs a pinned outgoing trace; one source may support multiple elements and multiple sources may support one element. Reuse an existing canonical definition by reference. Incoming canonical links: `derived_from` to `risks` elements; `uses` to `risks` elements or the whole artifact. Exact permitted selectors are in `schema.json` (`x-ai-pdlc-targets`).

## Verification

L0 parses one JSON-compatible YAML document. L1 enforces this closed schema. L2 checks IDs, trace origins, duplicate links, exact unknown/question bindings and the additional rules in `checks.yaml`. L3 resolves retained source fragments and canonical target revisions/types. L4 compares meaning and completeness against the supplied sources, including the package-specific review above. Local success does not approve the document or prove business truth.

Examples: `valid.yaml` expects local pass; `valid-draft.yaml` expects incomplete; `invalid.yaml` expects error (nonexistent trace origin). Example source IDs are synthetic; L3 needs actual retained source snapshots.

See [Template Rules](../TEMPLATE-RULES.md) and [Traceability](../../methodology/traceability.md).
