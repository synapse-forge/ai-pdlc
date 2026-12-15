# AI-PDLC — AI-Native Product Development Lifecycle

AI-PDLC is a versioned, spec-first workflow for building software and other technology products with AI agents and skills. It applies wherever agents do the work and humans are accountable for the result: software, documentation, data pipelines, content, hardware firmware, research artifacts, agent skills, tool definitions, and agent crews. Specialized agent pods handle the mechanical work (specifying, designing, building, testing, shipping, observing). Humans provide requirements and context, steer the pods, and approve or reject deliverables at each quality gate. A task's risk level determines how much process and human involvement it requires. The workflow exists to keep three failure modes in check: drift between the spec and the product, probabilistic errors, and uncontrolled complexity growth.

## Why it exists

AI coding agents raise delivery speed and lower delivery certainty. Three failure modes dominate, and classic methodologies (Waterfall, Agile, Lean, Spiral) were built for humans doing the work, so they have no controls for them:

- **Drift:** the spec and the product it describes part ways as changes pile up without a versioned anchor.
- **Probabilistic errors:** agents are confident, fluent, and sometimes wrong, so every generated output needs a verification path.
- **Uncontrolled complexity growth:** agents produce faster than humans can review, letting structure and dependencies grow beyond what anyone can audit.

AI-PDLC exists to keep these three in check. Drift is stopped by the versioned spec and revision pinning, probabilistic errors by deterministic checks and human gates, complexity growth by risk-gated autonomy and evidence-based review. It combines proven practices (phase gates, reviews, risk registers, retrospectives) and adds one new thing: the work itself moves to agents under continuous, risk-based verification.

## Key principles

- **Spec is the source of truth.** A testable, version-controlled specification anchors everything downstream. User Story acceptance criteria reference canonical requirements; behavioral tests verify those criteria against pinned revisions. Requirements needing analysis, inspection or demonstration retain that explicit verification method.
- **Versioned everything.** Specs, plans, prompts, skills, evals, data, configs, and the model checkpoint itself are pinned by revision or digest. Risk decisions, gate evidence, and rollbacks reference exact versions in retained history. Reproducibility and atomic rollback depend on the executor and its verified procedures.
- **Risk decides process, item by item.** Every work item is assessed for likelihood × consequence before an agent touches it. Risk class constrains autonomy; gate selection follows [Human gates](methodology/gates.md).
- **One shared governance risk register.** Every pod uses the same register for work-item assessments, R0-R3 decisions and escalations. Project risks and testable assumptions are documented in the Project Risk package; they may inform an action assessment but do not automatically assign its class or gate.
- **Context is a finite budget.** Pods exchange versioned artifacts and explicit scope instead of chat history. Each reasoning call is measured against its configured input budget; missing context stops the dependent action. These controls limit context loss but do not prove semantic completeness.
- **End-to-end traceability.** A revision-pinned chain links intent → spec → plan → code → test → deploy, so any artifact can be audited back to its origin.
- **A closed learning loop.** Evals and retrospectives feed back into pods, prompts, skills, and the methodology itself.

## Roles

Roles are hats; one person may wear several, but the author and approver of the same artifact must always be different people.

- **Product Owner (PO):** owns strategy, spec, retrospectives; approves, revises, rejects.
- **Technical Reviewer (TR):** owns design, plan, merge evidence; approves, revises, rejects.
- **Risk Owner (RO):** owns the risk register, class assignment, stop-work; raises or lowers classes, halts work.
- **Release Authority (RA):** owns release and operations; go, hold, rollback, mitigate, escalate.

Delegation is recorded and lands on a named human, never an agent. Security sign-off is RO authority and may be delegated to a named security owner.

## Risk model

Every work item is sized by risk before an agent touches it: a likelihood × consequence assessment yields a class (R0–R3) that constrains agent autonomy. Applicable gates depend on the operation, risk class, triggers, adoption mode, and project policy under [Human gates](methodology/gates.md). Raising a class is cheap and agent-initiated; lowering one always needs a human. The scoring matrix, class rules, register schema, and escalation behavior live in [risk-model/](risk-model/risk-model.md).

## Verification

Applicable deterministic checks (schema and contract validation, compile, lint, tests, non-determinism re-runs, budget checks) run automatically at the points required by the relevant contracts and policies. Those rules define check scope and permitted evidence reuse; [Verification](methodology/verification.md) governs result handling and continuation. Deterministic checks do not replace human gates.

Human gates sit only at judgment boundaries: strategy, spec, design, plan, merge, release, operations. Reviewers judge an evidence bundle (diffs, test results, traces, pinned digests), not raw code. Every decision lands in the versioned decision log; changing any pinned revision invalidates the decision and reopens the gate. A missing required role fails the gate closed and escalates it. There is no auto-approve.

Apply [Human gates](methodology/gates.md) for enforcement by adoption mode, decision recording, and continuation.

## Pods

Pods are reusable, composable agent teams behind a versioned interface: accepted operations, typed inputs and outputs, declared side effects, completion evidence. A pod consults another with a Consultation Request Pack (CRP), which bounds the requested outcome and scope. Merge review uses a Merge-Readiness Pack (MRP): the exact change set plus its review evidence. Pods exchange distilled artifacts instead of raw context; the Knowledge pod enforces context budgets.

| Pod | Owns | Gate |
| :--- | :--- | :--- |
| Product Strategy | business purpose, users/value, goals, product boundaries and strategic constraints | PO |
| Requirements / Spec | required system behavior, functional rules and applicable quality constraints; verifiable requirements and linked acceptance criteria | PO, class confirmed with RO |
| Architecture | decomposition, interfaces | TR: constitution, blast radius |
| UI/UX Design (optional) | UX flows, design system, mockups, component specs; heuristic and accessibility review evidence | TR: design evidence |
| Security & Compliance | security review of designs and compliance-relevant diffs | RO or delegated security owner |
| Planning | risk-classed tasks, sequenced for early risk burn-down | TR |
| Implementation (backend, frontend, data, mobile) | code, strictly against the plan | deterministic checks only; humans enter at merge |
| Testing / QA | unit, property, contract, AC-as-test suites | deterministic only |
| Orchestration | schedules pods, enforces gate chains, assembles MRPs | TR: evidence integrity |
| DevOps / Release | progressive delivery, rehearsed rollbacks, fitness functions | RA |
| Operations / SRE | observes drift and incidents, operates mitigations | RA |
| Analysis | retrospectives, evals, methodology change proposals | PO |
| Data / Fine-tuning | training and eval datasets, model fine-tuning, provenance | RO |
| Skills / Agents | new skills, tool definitions, agent crews; install requires eval evidence | TR: capability, blast radius |
| Knowledge / Context | distilled artifacts, context budgets | deterministic budget checks only |

Any pod may consult any other; the order above is a typical route. The invariant is the gate chain, not the order. Pods run required deterministic checks on their outputs; independent verification must be performed outside the producing pod. Optional pods exist only where the product has that surface; a product without a UI skips the UI/UX pod and its gates.

The [pod responsibility index](pod-definitions/README.md) links each pod's inputs, outputs, ownership boundaries and execution status. Knowledge indexes and groups incoming sources; Product Strategy owns their business context and Requirements owns their specified behavior. Mixed sources may supply both. A pod definition does not by itself provide an executor or an artifact package.

Interfaces are machine-checkable, and conformance is tested at the boundary. Handoffs (specs, plans, CRPs, MRPs, evidence, gate decisions) have canonical types and schema versions; artifacts name their producer and pin inputs to revisions or digests, large content is referenced rather than embedded, and private memory and chat history are never implicit inputs. Payloads defined by AI-PDLC use JSON Schema, with producers and consumers validating independently and contract checks in CI; invalid input fails explicitly or returns for clarification. Transport, tools, events, tracing, and provenance reuse existing protocols (MCP, A2A, OpenAPI, AsyncAPI, CloudEvents, OpenTelemetry, in-toto, SLSA). Contract changes are versioned and compatibility-tested; schema validity proves nothing about correctness or approval, and no handoff can silently change scope, authority, acceptance criteria, or risk-based gates.

*Constitution: the project's fixed design laws (for example, simplicity, no premature abstraction). Fitness functions: automated checks that a release is healthy (for example, performance and cost thresholds).*

## Usage example

Under full governance, a task to fix a label in the billing UI starts at R0. If the task also requires a schema change used by the payment service, the agent reassesses it as R2 before using the expanded scope. The scope change receives TR review and any further decisions required by [Human gates](methodology/gates.md); merge requires PO, TR, and RO review, and release requires RA sign-off. The reclassification lands in the risk register and feeds the Analysis pod's retrospective. The same holds when a pod writes a skill for later reuse: the skill ships as a work item — class, eval evidence, gate — not as a silent habit.

## Built on existing practice

Risk-driven process (Spiral), risk registers, and likelihood × consequence assessment; NIST AI RMF; ISO 31000 and ISO 26262 scaling; GitHub Spec Kit's spec-first workflow; Tikal's Twelve-Factor Agentic SDLC; OpenAI's Practices for Governing Agentic AI Systems. Interfaces: JSON Schema, OpenAPI, AsyncAPI, CloudEvents. Context and orchestration: MCP, A2A, OpenAI Agents SDK, Semantic Kernel, CrewAI. Design: UI/UX Pro Max skill. Observability and provenance: OpenTelemetry, W3C Trace Context, in-toto, SLSA. Verification: pytest, Hypothesis, Pact, Ruff, ESLint, SonarQube, CodeQL, axe (accessibility). Delivery and evaluation: GitHub Actions / GitLab CI, canary releases, feature flags, promptfoo. AI-PDLC defines only what these do not cover: domain payloads, risk classes, and gate behavior.

## Scope of comparison

AI-PDLC targets explicit source-to-artifact traces, bounded file handoffs, deterministic validation and risk-governed decisions. These are design objectives, not evidence of superiority over other frameworks. Evaluate them against reproducible tasks, retained inputs, check results, semantic defects and call costs. The current local implementation covers initial documentation pods; later pods and production model integration remain separate work.

## Non-goals

AI-PDLC does not pick your LLM (model choice is per-task and evidence-backed), does not replace human product judgment, and does not let agents put self-written skills into service without a class and a gate. The implemented subset is the [local documentation route](tooling/README.md): Knowledge, Product Strategy, Requirements and independent-verifier execution with a reasoning adapter, deterministic checks and gated publication of exact accepted specification revisions. Other pods remain architectural definitions. Provider integration and Git commit/merge automation are not implemented.
