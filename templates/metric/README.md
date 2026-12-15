# Metric

Measurement definitions, inputs and calculation semantics; targets and observed results remain distinct.

- Type: `metric`; family: `catalog`; version: `0.2.0`.
- Content owner: product-strategy. Availability of an agent is separate from availability of this package.
- Basis: Framework contract: telemetry interchange formats do not specify a business metric definition. Optional executable calculations use the bounded shared business-logic profile.
- Boundary: A metric definition is not a measured value or a target. Goal thresholds remain in Project Context or the owning requirement, linked to the metric.

## Projection instructions

L4 checks denominator/population alignment, units, window/timezone, rounding, missing inputs and zero cases. Preserve the stated calculation; do not invent missing conventions. The calculation can remain prose or use the [shared FEEL/DMN representation](../BUSINESS-LOGIC.md). Its input names must match the existing metric inputs. A structured calculation replaces the authoritative prose; the metric ID and evidence remain stable. Unsupported rounding/precision or decision features are incomplete.

Preserve IDs across revisions. Body `basis` is the default claim basis; an element-level `basis` overrides it. Keep the source's claim basis; document approval does not turn a hypothesis into evidence. Use `null` plus an exact `open_issues` target for unknown required content; empty lists mean examined and not applicable. Do not copy sample values from the seed.

Every substantive element needs a pinned outgoing trace; one source may support multiple elements and multiple sources may support one element. Reuse an existing canonical definition by reference. Incoming canonical links: `uses` to `metrics` elements or the whole artifact. Exact permitted selectors are in `schema.json` (`x-ai-pdlc-targets`).

## Verification

L0 parses one JSON-compatible YAML document. L1 enforces this closed schema. L2 checks IDs, trace origins, duplicate links, exact unknown/question bindings and the additional rules in `checks.yaml`. L3 resolves retained source fragments and canonical target revisions/types. L4 compares meaning and completeness against the supplied sources, including the package-specific review above. Local success does not approve the document or prove business truth.

Examples: `valid.yaml` expects local pass; `valid-draft.yaml` expects incomplete; `invalid.yaml` expects error (nonexistent trace origin). Example source IDs are synthetic; L3 needs actual retained source snapshots.

See [Template Rules](../TEMPLATE-RULES.md) and [Traceability](../../methodology/traceability.md).

The schema also permits `uses` links to the listed nested definition IDs; refer to `x-ai-pdlc-targets` for the exact collections.

Migration from 0.1.0 uses a new artifact revision and package/schema version; historical records are retained. `valid-feel.yaml` exercises the actual engine; `invalid-feel.yaml` rejects an undeclared input. Example and DMN binding IDs require source traces. Consumers may address bound decision/rule IDs through `uses`.
