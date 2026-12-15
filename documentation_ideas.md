# Documentation for Agentic Development

> Working notes — not authoritative framework instructions.

## General principles

- **Clear purpose:** Give each document a distinct purpose and keep it understandable to agents and reviewers.
- **Canonical ownership:** Documents may describe different perspectives of the same event. Each requirement, rule, or behavior definition has one authoritative owner; other documents reference it.
- **Canonical storage:** Keep approved requirements, specifications, and ADRs in versioned project files. `projection/` is a rebuildable view; `workspace/` preserves change proposals, approvals, and verification results. A projection must not be the only copy of an approved definition or decision; rebuilding must preserve these records and their IDs.
- **Observed and intended behavior:** Distinguish observed behavior, approved requirements, and proposed changes. Record sources, versions, approval status where applicable, and whether the information is current. Agreement between code and tests does not establish a correct business requirement.
- **Completeness:** Provide requirements and dependencies for the agreed task scope. Mark missing information as gaps; agents must not fill them with guesses.
- **Consistency:** Keep terminology, constraints, and behavior consistent. Flag contradictions for human resolution before implementing affected behavior.
- **Modifiability:** Version documents, retain change history, and assess impact on linked artifacts. Preserve IDs across revisions and update affected definitions and references together.
- **Traceability:** Connect source fragments, requirements, scenario elements, stories and their acceptance criteria, tests, and implementation through stable IDs and typed relationships. Reference individual elements where needed. Store each relationship once; add links only for distinct traceability needs.
- **Verifiability:** Give each requirement an expected outcome and a verification method: test, analysis, inspection, or demonstration. Document validation does not prove correct implementation; test links alone prove neither coverage nor successful execution.
- **Derived views:** Generate ontologies, reverse links, graphs, and plan views from canonical data; do not edit them manually or create competing definitions. Record source versions; source or template changes make affected views and reviews stale. Refresh affected areas and investigate newly discovered dependencies; unchanged areas need no routine reconstruction.
- **Template compliance:** Every new or migrated document uses a predefined template and schema. Prefer established formats where suitable and validate against their native contracts.
- **Validation and review:** Use schemas for structure, validators for cross-element rules, and independent review for meaning. Structural validity does not prove semantic correctness or completeness.
- **Agent context:** Assign bounded work areas and supply task-relevant sources, dependencies, and shared constraints at identified versions. Retrieve source fragments as needed; summaries do not replace evidence. Reconcile shared definitions before accepting parallel results.

## Document types

### Reusable templates

The framework maintains a library of specialized and universal templates sharing common metadata, IDs, and typed references. Each usable template defines its purpose, ownership boundaries, fixed structure and schema, required and conditionally required content, optional content, references, and readiness checks. Families provide reusable structures but do not replace these contracts. Detailed templates and schemas remain to be developed.

### Templates and formats

| Type | Template or format | Responsibility and relationships |
| --- | --- | --- |
| Project Context | Guide / Overview / Project Context | Defines shared purpose, goals, boundaries, and decision context. |
| Metric | Catalog / Metric | Defines what is measured, its calculation, units, applicable periods and cohorts, and referenced inputs. |
| Risk / Validation | Catalog / Risk and Validation | Records a risk or testable assumption, consequences, verification method, evidence, and possible responses. |
| Idea | Catalog / Idea | Records a problem, proposed solution, expected value, review status, and open questions; does not by itself authorize implementation. |
| Roadmap | Catalog / Delivery Plan | Defines planned outcomes, stages, dependencies, estimates, and references to requirements or ideas. A planning item may require multiple User Stories. |
| User Journey | Scenario / User Journey | Describes the user's end-to-end experience; its steps reference relevant Use Cases. |
| Use Case | Scenario / Use Case | Defines system behavior within an interaction, including alternative and error flows; references applicable specification requirements and models. |
| User Story | Task template with Acceptance Criteria | Defines a small, bounded implementation or change task and its embedded observable acceptance conditions in one template and schema. Criteria retain stable IDs and links to canonical requirements for direct test references. Approved behavior changes update the canonical requirements. |
| Gherkin Tests | Gherkin syntax | Describe behavioral checks linked to Acceptance Criteria within User Stories and the canonical requirements they verify. Execution results provide evidence of completion. |
| Domain Model | Domain model schema | Defines entities, fields, relationships, states, transitions, and structural invariants. References business policies governing operations on the model rather than redefining them. |
| Data Schema | JSON Schema where applicable | Defines concrete data structures, field types, required fields, and allowed values; links to the Domain Model and requirements. Reuses canonical schema definitions, including those embedded in interface contracts. |
| Architecture Specification | Architecture template and model schema | Defines component or context responsibilities, relationships, and decisions linked to requirements. |
| Interface Contract | OpenAPI for HTTP APIs; AsyncAPI for message-driven APIs | Defines HTTP operations, parameters, requests, responses, errors, and security schemes, or message channels, messages, and operations; references data schemas and canonical requirements. Uses native formats rather than a custom API description format. |
| UI Component | Catalog / UI Component | Defines anatomy, properties, variants, states, events, and local interaction and accessibility behavior; references shared quality requirements. |
| UI Layout | Layout model schema | Defines composition, nesting, slots, and layout constraints with component and token references. |
| Navigation Specification | Navigation map / interaction model schema | Defines navigation destinations, routes and parameters, transition triggers and conditions, back navigation, deep links, and navigation state restoration. Links to Use Cases and UI layouts; references shared access policies without redefining them. |
| Design Tokens | DTCG format | Defines typed design values and aliases using the external format contract. |
| Tone Guide | Guide / Overview | Defines shared voice, writing rules, situational tone, and examples. |
| Narrative Guide | Guide / Overview | Defines narrative composition, pacing, transitions, text constraints, and examples; references shared tone rules. |
| System Message | Catalog / System Message | Defines immediate UI feedback for action results, errors, validation, empty states, and access restrictions: text, language, parameters, and references to usage context. |
| Notification | Catalog / Notification | Defines event-based notifications: trigger references, delivery conditions, recipients, channels, content, and destination; references event definitions and shared policies. |
| Glossary | Catalog / Glossary | Defines canonical terms, meanings, permitted names, and links to related concepts. |

Tone and Narrative Guides are separate applications of Guide / Overview; narrative text constraints stay in that guide. System Message, Notification, and Glossary use distinct specialized schemas. Distinguish system messages from notifications by purpose and delivery mechanism, not by whether they appear inside the application. Message text references the behavior governing its display without redefining it; guide examples are not automatically approved interface copy.

### Scoped Specification

Define one reusable template and schema with the following structure:

- Common metadata.
- Area of responsibility and boundaries.
- Requirements and rules with stable IDs.
- Typed blocks where applicable: conditions and consequences, parameters, formulas, and references to decision tables.
- References to related definitions and verification methods.

Use only applicable blocks. Different subject areas do not require separate templates when the approved blocks preserve their meaning.

Use a shared optional FEEL block for business calculations in any package that explicitly supports the representation. Keep each calculation at one canonical owner and reference it elsewhere; FEEL is not mandatory for unsupported specialized mathematics.

Validate structure and inputs with JSON Schema, and expressions and approved examples with an existing FEEL engine. Pin the supported FEEL version and engine version in the template package; define rounding where relevant.

Represent decision tables in native DMN `.dmn` files, referenced by file and decision ID from the canonical owning document. Treat them as companion files under its `revision`; do not duplicate their rules in YAML.

Use a predefined DMN template and checks, official XSDs, and an existing DMN validator, available locally with pinned versions. Checks cover model and expression validity, hit-policy violations, applicable gap/overlap analysis, and approved input/output examples. Unsupported checks remain explicitly unverified. Extend Template Rules to allow native templates and schemas before implementing DMN support.

### Project Context

The executable six-block package and producing instruction are maintained in [Project Context](templates/project-context/schema.json) and [Product Strategy](pod-definitions/product-strategy/README.md); the notes below describe its purpose, not separate runtime rules.

Include information agents need to understand the system's purpose, permitted boundaries, and basis for decisions. Use six blocks:

1. **Problem and purpose:** Why the solution is needed and what it is intended to achieve.
2. **Users and value:** Who benefits and how; reference detailed personas and needs.
3. **Goals and success criteria:** Expected outcomes linked to canonical success measures.
4. **Product boundaries:** Included and excluded areas of responsibility.
5. **Key constraints:** Relevant environment, dependencies, and agreed conditions that constrain agent decisions.
6. **Current work context:** References to the agreed delivery scope and material assumptions, risks, and open questions.

Consolidate relevant context from sources, not whole documents. Reference detailed strategies, personas, metrics, risks, scenarios, and delivery plans at their canonical owners. Include domain-specific concerns only when relevant. Distinguish product exclusions from deferred work; planned work alone does not establish approved delivery scope. Unknown scope or success criteria remain explicit gaps.

## Working mechanisms

### Version control

- Use Git for documents and code, locally or on an internal server. No external hosting service is required.
- Give each agent task its own branch and working copy. Commit related document and code changes together.
- Pin verification results and approvals to exact commit IDs. Update the approved baseline only after required checks and Human Gates; a commit alone is not approval.
- Keep document `revision` and `template_version` separate. Git records repository history and snapshots.

### Controlled agent changes

- Write only files allowed by the task and framework rules, using permitted paths and templates. Check these limits before writing and when accepting results.
- Report validation failures, contradictions and gaps through the existing work-item report's approved structure, with evidence and affected IDs. Reference questions in the document's designated fields instead of duplicating them.
- If a reporting structure is missing or these limits need extending, notify the user and obtain a decision through the existing Human Gate. Do not invent extra files, fields or procedures.

### Source intake and refinement

Accept documents, source code, messages, and recordings as source evidence in their original formats; target-template requirements do not apply to original inputs. Preserve source versions and context, and link transcripts to recordings.

Start with an inventory of supplied sources and versions. Distinguish inventory, semantic analysis, and behavioral verification; record unexamined, unavailable, or unsupported evidence. Refine projections and relationships as analysis progresses.

Maintain one source processing map under the `map` contract in [Shared schemas](schemas/README.md): source identities, versions, fragments, groups, processing scope, and handling records with finding references, deferrals or exclusions. Account for all inputs and partially processed content. Store source-to-target relationships in canonical artifact links; derive lookup views under [Traceability](methodology/traceability.md#mapping-and-ownership).

- **Known owner:** Place information in the appropriate draft and record gaps beside the affected elements. Link new evidence to existing definitions; raise contradictions instead of creating competing requirements.
- **Unknown owner:** Keep a classification question linked to the source fragment until responsibility is resolved; do not create a specification merely to store a statement.
- **Deferred decision:** Record the reason and the condition for revisiting it.
- **Progressive refinement:** Use Project Context to assess relevance. Capture detailed requirements when purpose and ownership are understood, without waiting for all documentation to be complete.

### Starting conditions and analysis scope

Apply greenfield/brownfield classification per work area: code and documentation are independent conditions. Inaccessible or unexamined evidence is unknown, not absent. All combinations use the same template library, IDs, validation levels, and Human Gates.

| Code | Documentation | Initial work |
| --- | --- | --- |
| Absent | Absent | Elicit and agree on goals, scope, constraints, and requirements. |
| Absent | Present | Reconcile source requirements, confirm current intent, identify gaps, and create projections. |
| Present | Present | Compare documented and implemented behavior; resolve discrepancies. |
| Present | Absent | Recover observed behavior and clarify business intent with the owner. |

Without implementation, review requirements for consistency and readiness; implementation verification becomes possible as code is built.

Choose analysis depth by the planned change, uncertainty, dependencies, and consequences of failure. Size or platform alone does not determine it.

| Work boundary | Analysis approach |
| --- | --- |
| Small project or application | Analyze the agreed delivery scope as a whole when practical. |
| Large new system | Establish shared goals, boundaries, constraints, and an architectural outline; detail capabilities incrementally. |
| Large existing system | Map available components, interfaces, data, and dependencies; recover selected capabilities and relevant dependencies in detail. |
| Module of an existing system | Analyze the module and relevant host-system contracts, consumers, shared data, and policies, including when the module itself is new. |

New and existing mobile or web applications follow their code/documentation condition; platform constraints determine applicable content, not a separate workflow.

- **Boundaries:** Record analysis and permitted change boundaries in Project Context and the current work item. Dependencies may broaden analysis within permitted access; they do not authorize changes elsewhere.
- **Expansion:** Extend analysis when shared data, unknown consumers, conflicting evidence, or failed checks reveal material dependencies. Missing graph links do not establish isolation.
- **Progress:** A large system needs a broad map with explicit unknowns and verified detail for selected work. Complete reconstruction is not a prerequisite for its first change; apply the readiness criteria below.

### Template selection and source conversion

1. **Select:** Use a matching approved specialized template; otherwise project the content through an approved universal template. Assess potential specialization separately for framework development; it does not block a valid universal projection. Agents must not invent fields or treat arbitrary text as a substitute for required structured data. Record any representation limitations and their effect on downstream use.
2. **Separate responsibilities:** Split mixed source content into the appropriate document types. For example, place an interaction flow in a Use Case and its separately defined business rules in a linked scoped specification. Reuse existing canonical owners instead of creating duplicate definitions.
3. **Preserve coverage:** Allow one-to-many and many-to-one source mappings. Preserve meaning, evidence status, and unresolved questions; do not discard content silently or turn ideas and obsolete statements into current requirements. Keep visual assets and sample domain data as referenced evidence, without requiring a framework template for each application data type.
4. **Verify:** Check target artifacts against their schemas or native formats, and validate typed references and required cross-document rules. Apply [Verification](methodology/verification.md#completing-a-conversion-task) for completion criteria, permitted draft limitations and when [L4 semantic review](#semantic-review-l4) is required. Record omitted checks and unresolved coverage. Assess downstream readiness separately.

### Artifact relationships

- Use Sphinx-Needs through a template-aware adapter for the artifact graph. Represent artifacts and their addressable elements as separate nodes, including elements within one file.
- Extract code dependencies with language-aware analyzers and available runtime evidence; link this technical index to artifact references. Sphinx-Needs does not replace code analysis. Mark unresolved dynamic or configuration-dependent links.
- Give source fragments without IDs persistent technical IDs linked to their source version and location; leave original inputs unchanged.
- Distinguish confirmed relationships from inferred candidates. Candidate links guide retrieval and review; they do not establish coverage or authorize changes.
- Define an approved representation for per-link evidence, review status, and optional confidence. Ordinary Sphinx-Needs links do not provide these attributes; agent confidence is not a calibrated probability.
- Confirm candidate relationships through existing review and Human Gate rules.

### Semantic review (L4)

Review documentation independently of its producer before relying on it as an approved baseline, against an explicit scope, target phase, and input versions. Apply these subjects according to document type:

- **Fidelity and source coverage:** Preserve source meaning, conditions, exceptions, and evidence status without unsupported additions.
- **Purpose, scope, and value:** Check alignment with agreed goals, project boundaries, and document responsibility. Proactively assess proposed ideas for expected benefit, complexity, risks, and simpler alternatives. Recommend adoption, revision, deferral, or rejection with evidence and explicit uncertainty; missing evidence alone does not justify rejection.
- **Clarity:** Identify ambiguous actors, conditions, terms, and values that permit conflicting interpretations.
- **Consistency and ownership:** Identify contradictions and competing definitions within and across documents.
- **Sufficiency:** Check required behavior and dependencies for the next task, including applicable corner cases: boundaries, state combinations, cancellation, retries, concurrency, failures, and recovery.
- **Verifiability:** Require observable outcomes and an objective verification method for requirements.
- **Feasibility:** Check compatibility with known constraints; record unproven assumptions that require investigation.

Compare selected source fragments and projected elements in both directions. Use a current ontology to retrieve related canonical fragments, then assess the applicable subjects. Record evidence-linked findings, reviewed scope and versions, and unreviewed areas in the existing work item. Treat proposed scenarios as questions until approved through the existing Human Gate. Recheck corrections and affected dependencies.

Recommendations are separate from validation failures and do not authorize discarding source content. The user makes the final decision. If it differs from the recommendation, record the decision and any stated rationale, then proceed subject to existing validation and approval requirements.

Ontology entries must link to document elements at identified versions and retain cross-type relationships. Mark stale or incomplete coverage explicitly. Use the ontology to select context; source comparison is required even without suspicious signals, and retrieval may extend beyond recorded links to investigate gaps. Review conclusions apply only to the recorded scope and criteria and do not prove completeness.

### Draft validity and implementation readiness

Define two independent minimums:

- **Project minimum:** Specify the template types and content needed for the target phase and agreed scope, including conditional applicability. A project may use any applicable subset satisfying this minimum, including all types; unused templates require no empty documents. Input volume does not determine sufficiency.
- **Document minimum:** Required and applicable conditionally required content must satisfy the template's checks. Optional content may remain absent.

Schemas must allow drafts to represent explicit gaps without fabricated values. Passing structural validation does not imply that either minimum is satisfied or that the document is approved and ready for use.

Track source accounting, conversion, approval, and implementation readiness separately. A question or deferral records outstanding work; it does not by itself establish that the associated content has been converted. Complete source accounting does not prove that all necessary system requirements have been identified.

Readiness follows the agreed target-phase minimum. Before implementation, require approved and verifiable requirements for the work slice, valid references, consistent and checked material dependencies, defined verification, recorded approvals, and resolved blocking gaps. For existing systems, also establish the baseline described in [Task verification](#task-verification).

Stop deepening analysis once the target-phase conditions are met; record its boundary and remaining uncertainties in the current work item. Unresolved impact blocks dependent implementation, not investigation or unrelated work. Exhausting time or context budgets requires revising the scope or continuing investigation, not declaring readiness.

### Canonical ownership and document boundaries

Assign ownership to individual definitions with stable IDs. Search existing definitions by ID, subject, applicable conditions, and behavior before creating another. Reuse matching definitions; differences concerning the same definition are proposed changes or conflicts, not automatic new requirements. For new definitions, select the template by its responsibility, then the document by its approved scope. Universal templates must not redefine information owned elsewhere.

One matching document means extending that owner; no match requires proposing a new scope; multiple matches require resolving the overlap. Preserve IDs when transferring ownership. Split independently understandable and verifiable areas, not files merely exceeding a line count or to match individual agent tasks. Recheck the current baseline before applying changes.

Schemas distinguish definitions from references and restrict definition kinds to their owning template. Validators check unique canonical IDs and resolvable links; derive the owner index from definitions rather than maintaining a competing register. Semantic equivalence between differently worded statements still requires review when uncertain.

### Human Gate

Require a Human Gate when establishing or changing document responsibilities, approving template contract changes, or resolving conflicting definitions or ownership. Routine changes within approved boundaries follow normal change review.

1. **Prepare:** In the current User Story, Change Request, or documentation task, record the proposed action and scope, existing definitions or contracts checked and why they do not fit, affected IDs, and a proposed diff. Keep the proposal outside the approved baseline.
2. **Decide:** Reviewers selected under [Human gates](methodology/gates.md) approve, reject, or request revision; apply its authority and author/approver separation rules. Record the reviewers, decision, proposal revision, baseline version, and any conditions in the same work item; no separate approval document is required.
3. **Recheck:** Apply [Human gates — Resume or change inputs](methodology/gates.md#resume-or-change-inputs) to decision validity, including cosmetic edits to reviewed content.
4. **Apply:** Satisfy approval conditions before applying the affected changes. Update canonical definitions and references, then run the required checks.

Pause only work that depends on the unresolved decision. Silence is not approval.

### Task verification

- Before changing an existing system, verify projected behavior within the agreed scope against versioned code, configuration, tests, and, where possible, execution. Establish regression checks for affected behavior; record discrepancies and unverified claims.
- For features, verify new behavior and relevant regressions; for refactoring, preserve agreed external behavior; for fixes, reproduce the defect where possible, verify its correction, and check related scenarios.
- Use Gherkin for behavioral checks; add applicable verification for performance, compatibility, data migration, and recovery or rollback.
- Record verification results against the requirements, User Story, code, and test versions used. Close a story only when all its Acceptance Criteria are verified, required regression checks pass, and implementation and specification changes have been reviewed for consistency.

## Coverage still to define

Define detailed contracts for the remaining areas. Track coverage through canonical references, explicit gaps, or justified non-applicability; do not duplicate requirements in a coverage overview.

| Area | Required content | Document form |
| --- | --- | --- |
| Data | Logical models, field definitions and constraints, reports, acquisition, integrity, retention, and deletion | Domain Model, Data Schema, and scoped specifications |
| External interfaces and integrations | User, software, hardware, and communication interfaces; exchanged data and interaction requirements | Scoped specifications, Interface Contract, and applicable standard contracts |
| Quality | Measurable quality requirements and verification conditions | Scoped specifications |
| Internationalization and localization | Supported languages, locales, and related behavior | Scoped specifications |
| Analysis models | Relevant state, decision, and flow models | Domain Model, Navigation Specification, and other applicable model contracts or established notations, referenced by requirements |
