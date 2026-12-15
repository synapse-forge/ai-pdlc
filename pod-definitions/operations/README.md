# Operations / SRE

Architecture vision; operational executor and incident-output contract pending.

Owns runtime observation, incident analysis and authorized mitigations.

- **Input:** deployed versions, telemetry/incident evidence, governing specifications and operational permissions.
- **Proposed agent and tools:** an incident analyst relates observations to affected versions; monitoring tools collect evidence and operational tools apply only authorized actions.
- **Output / consumers:** incident/drift findings, mitigation results and affected references for Orchestration, Analysis and the responsible subject pods.
- **Boundary:** observations describe actual behavior; they do not automatically redefine desired behavior. RA owns operational decisions; RO handles risk escalation under the [Risk Model](../../risk-model/risk-model.md).

Follow the common [handoff rules](../README.md#handoffs) and applicable [Human gates](../../methodology/gates.md).
