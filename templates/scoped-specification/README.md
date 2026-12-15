# Scoped Specification

Bounded requirements, business rules and constraints without a suitable specialized owner. Type `scoped_specification`, family `scoped_specification`, package 0.3.0; owner: Requirements.

Preserve scope, exclusions, applicability, claim basis, verification and stable requirement IDs. Reuse an existing canonical definition before creating another. This is not a single store for all unmatched project information.

Requirement `text` accepts prose or the optional [shared business-logic representation](../BUSINESS-LOGIC.md). A structured representation replaces the authoritative textual rule. DMN bindings and independent examples need source traces. Consumers use `constrained_by` to an exact requirement or bound decision/rule ID. The owning requirement supplies the binding's claim basis.

L0-L2 validate the schema, documented unknowns, trace origins and any declared FEEL/DMN profile. L3 resolves evidence and native companion hashes. L4 checks source fidelity, applicability, objective verification, units and representation limits. An engine pass does not establish semantic correctness or approval; existing risk/gates apply.

Migration from 0.2.0 changes schema/package version in a new revision and retains old bytes. Existing prose can remain unchanged. When converting prose into executable logic, preserve the requirement ID and trace, keep unresolved facts as open issues, and add independent examples. Other native contracts and specialized mathematics remain unsupported; retain the gap rather than flattening their meaning.

Examples `valid*.yaml` expect local pass except `valid-draft.yaml` (incomplete). `invalid.yaml` expects error. `valid-dmn.yaml` requires its included immutable `.dmn` companion and the pinned local runtime. Example evidence is synthetic; it does not pass project L3 without retained source snapshots.
