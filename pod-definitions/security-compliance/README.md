# Security & Compliance

Architecture vision; executor and review-output contract pending.

Owns security/compliance review of requirements, designs and relevant changes, not human sign-off authority.

- **Input:** scoped specifications/designs/diffs, data-access context, applicable policies and evidence at identified versions.
- **Proposed agent:** a security reviewer identifies affected threats, constraints and missing evidence; existing scanners supply deterministic findings where applicable.
- **Output / consumers:** evidence-linked findings and proposed mitigations for the responsible producer and Orchestration. Required behavior changes return to Requirements; technical changes return to Architecture or Implementation.
- **Boundary:** the agent cannot certify compliance or approve its own findings. RO or a named delegated security owner decides applicable gates under [Human gates](../../methodology/gates.md).

Follow the common [handoff rules](../README.md#handoffs); a scanner pass does not establish compliance.
