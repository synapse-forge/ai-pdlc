# DevOps / Release

Architecture vision; release executor and release/rollback contracts pending.

Owns delivery preparation, progressive rollout and rollback evidence.

- **Input:** exact reviewed change/build versions, verification/gate evidence, environment constraints and rollback criteria.
- **Proposed agent and tools:** a release coordinator assembles the release evidence and invokes authorized delivery tools; tools perform rollout and health checks.
- **Output / consumers:** versioned release/rollback records and observed results for Operations, Orchestration and Analysis.
- **Boundary:** RA makes applicable go/hold/rollback decisions under [Human gates](../../methodology/gates.md). A successful build or model recommendation cannot authorize deployment.

Follow the common [handoff rules](../README.md#handoffs). Documentation-only conversion does not invoke this pod.

The [Release/Rollback package](../../templates/release-record/README.md) records intent and evidence links. It does not deploy, roll back or grant release authority.
