# Planning

Architecture vision; planning executor pending. The [Delivery Plan](../../templates/delivery-plan/README.md) package exists; it references [User Stories/AC](../../templates/user-story/README.md) owned by Requirements. No planning executor is supplied.

Owns decomposition into bounded work items, dependencies and sequencing for early risk reduction under [Plan](../../methodology/workflow.md#6-plan).

- **Input:** authorized specifications, applicable design, risk records and delivery constraints.
- **Proposed agent:** a planner identifies independently verifiable tasks and dependencies. Orchestration, not the planner, dispatches them.
- **Output / consumers:** task scope, referenced requirements, verification needs and delivery sequence for Orchestration, Implementation and Testing. User Story acceptance criteria must refer to the governing requirements; unresolved behavior goes back to Requirements.
- **Boundary:** scheduling a task does not approve new behavior or lower its risk. Risk classification follows the [Risk Model](../../risk-model/risk-model.md); applicable plan review belongs to TR under [Human gates](../../methodology/gates.md).

Follow the common [handoff rules](../README.md#handoffs); existing conversion assignments are not evidence of an implemented planning pod.
