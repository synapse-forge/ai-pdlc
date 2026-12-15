# Implementation

Architecture vision; implementation agents are not included in the documentation runtime.

Owns code and configuration changes against authorized specifications and plans. Backend, frontend, data and mobile are specializations selected for the task, not mandatory separate agents.

- **Input:** bounded work item, pinned requirements/design/plan, repository baseline and declared verification criteria.
- **Proposed agent and tools:** a builder edits the assigned surface; build, lint and test tools produce actual results.
- **Output / consumers:** candidate changes linked to governing requirement IDs, check evidence and unresolved issues for Testing and Orchestration's merge review.
- **Boundary:** discovered requirement gaps return to Requirements; design conflicts return to Architecture. The builder does not silently expand scope, alter gates, merge or release its own work.

Follow [Version control](../../methodology/workflow.md#version-control), common [handoff rules](../README.md#handoffs) and applicable [Human gates](../../methodology/gates.md). The code-to-requirement link contract is still to be implemented.
