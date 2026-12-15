# AI-PDLC

AI-PDLC (AI-Native Product Development Lifecycle) is a versioned, spec-first workflow for building products with AI agents. Specialized agent pods do the mechanical work — specifying, designing, building, testing, shipping, observing — while humans provide requirements and context the specification, steer the pods, and approve or reject deliverables at each quality gate. Process and human involvement scale with risk and the operation's governing policy.

The full methodology is described in [DESCRIPTION.md](DESCRIPTION.md).

## Why it exists

AI coding agents raise delivery speed but lower delivery certainty. Classic methodologies were built for humans doing the work and have no controls for the three failure modes that dominate with agents:

- **Drift** — the spec and the product part ways as changes pile up without a versioned anchor.
- **Probabilistic errors** — agents are confident, fluent, and sometimes wrong; every generated output needs a verification path.
- **Uncontrolled complexity growth** — agents produce faster than humans can review.

AI-PDLC keeps these in check with a versioned spec and revision pinning, deterministic checks plus human gates, and risk-gated autonomy with evidence-based review.

## How it works

Every work item is assigned a risk class before an agent runs. Risk classes define autonomy and review requirements: cosmetic work (R0) runs fully autonomous with sampled audits, standard work (R1) is reviewed on evidence at plan and merge, core work (R2) — schema changes, auth, payments, migrations — is planned with a human in the loop, and critical work (R3) — secrets, PII, compliance, infra — is human-led with sign-off from every role at every applicable human decision boundary. Raising a class is cheap and can be agent-initiated; lowering one always requires a human decision. Gate selection and enforcement follow [Human gates](methodology/gates.md) for the operation, adoption mode, triggers, and project policy.

Applicable deterministic checks (compile, lint, tests, schema validation) run automatically at the points required by the relevant contracts and policies. Those rules define check scope and permitted evidence reuse; [Verification](methodology/verification.md) governs result handling and continuation. Deterministic checks do not replace human gates.

Human gates sit only at judgment boundaries — strategy, spec, design, plan, merge, release, operations — where reviewers judge an evidence bundle, not raw code. There is no auto-approve.

See [DESCRIPTION.md](DESCRIPTION.md) for roles, pods, interfaces, a worked example, and a comparison with existing approaches.

## Status

AI-PDLC provides methodology/pod instructions, the [template library](templates/TEMPLATE-RULES.md#template-registry), [shared handoff schemas](schemas/README.md), and [executable documentation agents and their orchestrator](tooling/README.md). Knowledge, Product Strategy, Requirements and Verifier use bounded reasoning inputs and deterministic tools; orchestration controls their sequence, corrections and gates. A file adapter substitutes only reasoning during simulation. Exact specification revisions can be checked, reviewed and published through existing gates. Provider integration, verified model context limits and Git commit/merge automation remain external setup or unimplemented. It does not pick your LLM or replace human product judgment.

## Getting started

Start with [DESCRIPTION.md](DESCRIPTION.md) for principles, risk classes, roles, pods, and interfaces. Follow [Workflow](methodology/workflow.md) for the process and its verification/gate rules, and [Template Rules](templates/TEMPLATE-RULES.md) for packages and document checks.

For the implemented documentation route, use [Project initialization](tooling/README.md#project-initialization) to create the project and first assignment from explicit settings, then run the orchestrator. Initialization does not process source documents or approve results. Completed conversions rebuild the documentation [projection](tooling/README.md#projection-generation); [Working File Layout](methodology/WORKING-FILE-LAYOUT.md) defines which files are created, when and why.

## Repository guide

Scope notes describe intended contents and link to current rule owners; they are not complete execution instructions or evidence of an implemented capability. Reference-only files point to existing rules instead of duplicating them.

| Directory | Responsibility |
| :--- | :--- |
| [artifacts](artifacts/README.md) | Meaning and responsibilities of exchanged or retained records; links to their owning contracts. |
| [evolution](evolution/README.md) | Review and adoption of changes to the framework itself. |
| [examples](examples/README.md) | Index of examples retained with their governing packages or rules. |
| [governance](governance/delegation.md) | Delegation boundaries; human authority and separation of duties are defined in [DESCRIPTION](DESCRIPTION.md#roles) and [Human gates](methodology/gates.md). |
| [methodology](methodology/workflow.md) | Common process, verification, gates, traceability, and per-project file layout. |
| [pod-definitions](pod-definitions/README.md) | All 15 pods: responsibility, handoffs, proposed agents and explicit execution status. |
| [reference-workflows](reference-workflows/README.md) | End-to-end scenarios applying existing rules; currently scope notes. |
| [risk-model](risk-model/risk-model.md) | Classification, autonomy, gate triggers, escalation, and the shared risk register. |
| [schemas](schemas/README.md) | Shared machine contracts not owned by a template package. |
| [templates](templates/TEMPLATE-RULES.md) | Document packages: structure, schema, declared checks, and package examples. |
| [tooling](tooling/README.md) | Documentation agents, orchestration, reasoning interface, source intake and L0-L3 executors. |

## Installation

See [Tooling](tooling/README.md) for the local Python setup and agent-orchestration commands. A hosted service/provider adapter is not included.

## Contributing

TBD.

## License

[Apache License 2.0](LICENSE)
