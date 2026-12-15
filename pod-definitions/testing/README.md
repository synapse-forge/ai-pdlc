# Testing / QA

Architecture vision for product testing; product-test agents are not implemented.

Owns unit, property, contract and acceptance-test suites and their execution evidence.

- **Input:** pinned requirements/acceptance criteria, interfaces, change scope and implementation candidates.
- **Proposed agent and tools:** a test analyst derives cases from those requirements; deterministic runners execute the suites and retain actual results. Model judgment cannot substitute for a test run.
- **Output / consumers:** tests linked to requirement IDs, results and explicit coverage gaps for Implementation and Orchestration. Implementation corrects code defects; Requirements resolves ambiguous expected behavior.
- **Boundary:** passing tests establishes only checked behavior. This pod neither changes the specification to match code nor approves a merge/release. Result handling follows [Verification](../../methodology/verification.md); decisions remain under [Human gates](../../methodology/gates.md).

For documentation today, L0-L3 tools and the separate [VerifierAgent](../../tooling/agents.py) already exist. L4 receives sources and candidates, returns findings to the producing pod, and must be assigned an independent executor when required. It does not imply that this broader Testing pod is implemented. Common [handoff rules](../README.md#handoffs) apply.

The [Gherkin Tests package](../../templates/gherkin-tests/README.md) provides native syntax/binding checks. Step execution and product-test agents remain separate work.
