# Interface Contract

Native HTTP or messaging interface contract with stable operation/message bindings.

- Type: `interface_contract`; family: `catalog`; version: `0.1.0`.
- Content owner: architecture. Availability of an agent is separate from availability of this package.
- Basis: [OpenAPI 3.1.2](https://spec.openapis.org/oas/v3.1.2.html) or [AsyncAPI 3.0.0](https://www.asyncapi.com/docs/reference/specification/v3.0.0). Versions are explicit, not inferred.
- Boundary: Native content is preserved as JSON text; it is not translated into bespoke operation prose. This package cannot certify full OpenAPI/AsyncAPI conformance yet.

## Projection instructions

Use OpenAPI for HTTP and AsyncAPI for asynchronous messaging. Bind stable IDs to operations, messages or schemas using RFC 6901 pointers. L4 checks errors, auth, payload meanings, compatibility and source fidelity. Current L2 checks parsing, version and pointers, then returns incomplete: a full standard validator with compatible dependency licenses is not installed. Do not approve on parser success.

Preserve IDs across revisions. Body `basis` is the default claim basis; an element-level `basis` overrides it. Keep the source's claim basis; document approval does not turn a hypothesis into evidence. Use `null` plus an exact `open_issues` target for unknown required content; empty lists mean examined and not applicable. Do not copy sample values from the seed.

Every substantive element needs a pinned outgoing trace; one source may support multiple elements and multiple sources may support one element. Reuse an existing canonical definition by reference. Incoming canonical links: `uses` to `bindings` elements or the whole artifact. Exact permitted selectors are in `schema.json` (`x-ai-pdlc-targets`).

## Verification

L0 parses one JSON-compatible YAML document. L1 enforces this closed schema. L2 checks IDs, trace origins, duplicate links, exact unknown/question bindings and the additional rules in `checks.yaml`. L3 resolves retained source fragments and canonical target revisions/types. L4 compares meaning and completeness against the supplied sources, including the package-specific review above. Local success does not approve the document or prove business truth.

Examples: `valid.yaml` expects incomplete until full native validation is available; `valid-draft.yaml` expects incomplete; `invalid.yaml` expects error (nonexistent trace origin). Example source IDs are synthetic; L3 needs actual retained source snapshots.

See [Template Rules](../TEMPLATE-RULES.md) and [Traceability](../../methodology/traceability.md).
