# Architecture

Architecture vision; output packages exist, executor pending.

Owns technical decomposition, interface design and architectural decisions satisfying the governing requirements.

- **Input:** pinned specifications, relevant product context, existing architecture/code evidence and project constraints.
- **Proposed agent:** a design analyst compares the existing solution with the required change and proposes the smallest sufficient design. Tools check available interface/model contracts.
- **Output / consumers:** architecture and interface candidates, decisions, requirement links and unresolved dependencies for Planning, Implementation, Testing and relevant UI/UX or Security review. Use [Architecture Specification](../../templates/architecture-specification/README.md), [ADR](../../templates/architecture-decision/README.md) and [Interface Contract](../../templates/interface-contract/README.md). Interface native conformance is still incomplete; package existence does not authorize dispatch.
- **Boundary:** design does not redefine product goals or required behavior. Return requirement conflicts through Orchestration to the owning pod. TR reviews applicable design decisions under [Human gates](../../methodology/gates.md).

Follow the common [handoff rules](../README.md#handoffs); an unavailable package remains an explicit gap.

The initial documentation route evaluates an explicit slice against [Architecture handoff criteria](../../methodology/verification.md#architecture-handoff): evidenced context, required behavior and applicable constraints, accepted dependencies, required validation and gates. Its `report.readiness` is the input-readiness result. It does not execute this pod or imply implementation readiness. The operator supplies the slice and measurable criteria; missing criteria block that handoff rather than becoming model assumptions.
