# Skills / Agents

Architecture vision; capability-development executor and evaluation contract pending.

Owns versioned skills, tool definitions and agent capabilities used by other pods.

- **Input:** a documented capability gap, existing instructions/tools, permitted changes and evaluation criteria.
- **Proposed agent and tools:** a capability maintainer first checks reuse, then prepares the smallest change; evaluation tools test the candidate against the declared cases.
- **Output / consumers:** candidate code/instructions, interface changes, evaluation evidence and limitations for Orchestration and the affected pods.
- **Boundary:** candidates cannot authorize their own installation or weaken their evaluation criteria. TR reviews capability and blast radius under [Human gates](../../methodology/gates.md); [agent growth is work](../../risk-model/risk-model.md#class-rules).

Framework instructions remain in their owning documents; executable agents/tools currently live in [tooling](../../tooling/README.md). This pod develops capabilities, whereas Orchestration schedules their use. Follow the common [handoff rules](../README.md#handoffs).
