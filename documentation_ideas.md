# Documentation for Agentic Development

## General principles

- **Clear purpose:** Give each document a distinct purpose and keep it understandable to agents and reviewers.
- **Canonical ownership:** Documents may describe different perspectives of the same event. Each requirement, rule, or behavior definition has one authoritative owner; other documents reference it.
- **Completeness:** Provide requirements and dependencies for the agreed task scope. Mark missing information as gaps; agents must not fill them with guesses.
- **Consistency:** Keep terminology, constraints, and behavior consistent. Flag contradictions for human resolution before implementing affected behavior.
- **Modifiability:** Version documents, retain change history, and assess impact on linked artifacts. Preserve IDs across revisions and update affected definitions and references together.
- **Traceability:** Connect source fragments, requirements, scenario elements, stories and their acceptance criteria, tests, and implementation through stable IDs and typed relationships. Reference individual elements where needed. Store each relationship once; add links only for distinct traceability needs.
- **Verifiability:** Give each requirement an expected outcome and a verification method: test, analysis, inspection, or demonstration. Document validation does not prove correct implementation; test links alone prove neither coverage nor successful execution.
- **Derived views:** Generate ontologies, reverse links, dependency graphs, and plan visualizations from canonical data. Build views on demand or save them; saved views must match source versions and must not be edited manually or become competing definitions.
- **Template compliance:** Every new or migrated document uses a predefined template and schema. Prefer established formats where suitable and validate against their native contracts.
- **Validation and review:** Schemas check required fields, types, and allowed structures; additional validators check ID uniqueness and references. Independent reviewers assess meaning and ambiguities: structural validity does not prove semantic correctness or completeness.
- **Agent context:** Supply only task-relevant documents, dependencies, and shared constraints at identified versions.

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
- Typed blocks where applicable: conditions and consequences, parameters, formulas, and decision tables.
- References to related definitions and verification methods.

Use only applicable blocks. Different subject areas do not require separate templates when the approved blocks preserve their meaning.

### Project Context

Include information agents need to understand the system's purpose, permitted boundaries, and basis for decisions. Use six blocks:

1. **Problem and purpose:** Why the solution is needed and what it is intended to achieve.
2. **Users and value:** Who benefits and how; reference detailed personas and needs.
3. **Goals and success criteria:** Expected outcomes linked to canonical success measures.
4. **Product boundaries:** Included and excluded areas of responsibility.
5. **Key constraints:** Relevant environment, dependencies, and agreed conditions that constrain agent decisions.
6. **Current work context:** References to the agreed delivery scope and material assumptions, risks, and open questions.

Consolidate relevant context from sources, not whole documents. Reference detailed strategies, personas, metrics, risks, scenarios, and delivery plans at their canonical owners. Include domain-specific concerns only when relevant. Distinguish product exclusions from deferred work; planned work alone does not establish approved delivery scope. Unknown scope or success criteria remain explicit gaps.

## Working mechanisms

### Controlled agent changes

- Write only files allowed by the task and framework rules, using permitted paths and templates. Check these limits before writing and when accepting results.
- Report validation failures, contradictions and gaps through the existing work-item report's approved structure, with evidence and affected IDs. Reference questions in the document's designated fields instead of duplicating them.
- If a reporting structure is missing or these limits need extending, notify the user and obtain a decision through the existing Human Gate. Do not invent extra files, fields or procedures.

### Source intake and refinement

Accept documents, messages, and recordings as source evidence in their original formats; target-template requirements do not apply to original inputs. Preserve source versions and context, and link transcripts to recordings.

Maintain one source processing map using the approved Catalog template: source version and fragment → target element, open question, deferred decision, or justified exclusion. Account for all inputs, including partially processed documents. Store references and processing outcomes rather than copies of source text or requirements. Reuse provenance records; a separate file is not required, and additional views are generated.

- **Known owner:** Place information in the appropriate draft and record gaps beside the affected elements. Link new evidence to existing definitions; raise contradictions instead of creating competing requirements.
- **Unknown owner:** Keep a classification question linked to the source fragment until responsibility is resolved; do not create a specification merely to store a statement.
- **Deferred decision:** Record the reason and the condition for revisiting it.
- **Progressive refinement:** Assess relevance against the current Project Context. Capture detailed requirements when their purpose and ownership are understood, without waiting for every project document to be complete.

### Template selection and source conversion

1. **Select:** Use a matching approved specialized template; otherwise project the content through an approved universal template. Assess potential specialization separately for framework development; it does not block a valid universal projection. Agents must not invent fields or treat arbitrary text as a substitute for required structured data. Record any representation limitations and their effect on downstream use.
2. **Separate responsibilities:** Split mixed source content into the appropriate document types. For example, place an interaction flow in a Use Case and its separately defined business rules in a linked scoped specification. Reuse existing canonical owners instead of creating duplicate definitions.
3. **Preserve coverage:** Use the source processing map to trace converted content to conforming target artifacts, allowing one-to-many and many-to-one mappings. Preserve meaning, evidence status, and unresolved questions; do not silently discard content or turn ideas and obsolete statements into current requirements. Retain visual assets and sample domain data as referenced evidence; a new kind of application data does not by itself require a framework template.
4. **Verify:** Check target artifacts against their schemas or native formats, validate typed references and required cross-document rules, and perform [L4 semantic review](#semantic-review-l4). Missing mappings or loss of meaning prevent declaring conversion complete. Assess downstream readiness separately.

### Semantic review (L4)

Review documentation independently of its producer before downstream use, against an explicit scope, target phase, and input versions. Apply these subjects according to document type:

- **Fidelity and source coverage:** Preserve source meaning, conditions, exceptions, and evidence status without unsupported additions.
- **Purpose, scope, and value:** Check alignment with agreed goals, project boundaries, and document responsibility. Proactively assess proposed ideas for expected benefit, complexity, risks, and simpler alternatives. Recommend adoption, revision, deferral, or rejection with evidence and explicit uncertainty; missing evidence alone does not justify rejection.
- **Clarity:** Identify ambiguous actors, conditions, terms, and values that permit conflicting interpretations.
- **Consistency and ownership:** Identify contradictions and competing definitions within and across documents.
- **Sufficiency:** Check required behavior and dependencies for the next task, including applicable corner cases: boundaries, state combinations, cancellation, retries, concurrency, failures, and recovery.
- **Verifiability:** Require observable outcomes and an objective verification method for requirements.
- **Feasibility:** Check compatibility with known constraints; record unproven assumptions that require investigation.

Compare selected source fragments and projected elements in both directions. Use a current ontology to retrieve related canonical fragments, then assess the applicable subjects. Record evidence-linked findings, reviewed scope and versions, and unreviewed areas in the existing work item. Treat proposed scenarios as questions until approved through the existing Human Gate. Recheck corrections and affected dependencies; changes invalidate affected review conclusions.

Recommendations are separate from validation failures and do not authorize discarding source content. The user makes the final decision. If it differs from the recommendation, record the decision and any stated rationale, then proceed subject to existing validation and approval requirements.

Ontology entries must link to document elements at identified versions and retain cross-type relationships. Mark stale or incomplete coverage explicitly. Use the ontology to select context; source comparison is required even without suspicious signals, and retrieval may extend beyond recorded links to investigate gaps. Review conclusions apply only to the recorded scope and criteria and do not prove completeness.

### Draft validity and implementation readiness

Define two independent minimums:

- **Project minimum:** Specify the template types and content needed for the target phase and agreed scope, including conditional applicability. A project may use any applicable subset satisfying this minimum, including all types; unused templates require no empty documents. Input volume does not determine sufficiency.
- **Document minimum:** A document is sufficiently filled when its required and applicable conditionally required content satisfies the template's checks. Optional content may remain absent. Readiness for the intended downstream use also requires valid references, consistent dependencies, required approvals, and no blocking gaps.

Schemas must allow drafts to represent explicit gaps without fabricated values. Passing structural validation does not imply that either minimum is satisfied or that the document is approved and ready for use.

Track source accounting, conversion, approval, and implementation readiness separately. A question or deferral records outstanding work; it does not by itself establish that the associated content has been converted. Complete source accounting does not prove that all necessary system requirements have been identified.

Implement a work slice only when its applicable requirements are approved and verifiable, its dependencies are consistent, and blocking gaps are resolved. Gaps outside that dependency scope do not block unrelated work.

### Canonical ownership and document boundaries

Assign ownership to individual definitions with stable IDs. Search existing definitions by ID, subject, applicable conditions, and behavior before creating another. Reuse matching definitions; differences concerning the same definition are proposed changes or conflicts, not automatic new requirements. For new definitions, select the template by its responsibility, then the document by its approved scope. Universal templates must not redefine information owned elsewhere.

One matching document means extending that owner; no match requires proposing a new scope; multiple matches require resolving the overlap. Preserve IDs when transferring ownership. Split independently understandable and verifiable areas, not files merely exceeding a line count or to match individual agent tasks. Recheck the current baseline before applying changes.

Schemas distinguish definitions from references and restrict definition kinds to their owning template. Validators check unique canonical IDs and resolvable links; derive the owner index from definitions rather than maintaining a competing register. Semantic equivalence between differently worded statements still requires review when uncertain.

### Human Gate

Require a Human Gate when establishing or changing document responsibilities, approving template contract changes, or resolving conflicting definitions or ownership. Routine changes within approved boundaries follow normal change review.

1. **Prepare:** In the current User Story, Change Request, or documentation task, record the proposed action and scope, existing definitions or contracts checked and why they do not fit, affected IDs, and a proposed diff. Keep the proposal outside the approved baseline.
2. **Decide:** The user or designated requirements owner approves, rejects, or requests revision. Record the reviewer, decision, proposal revision, baseline version, and any conditions in the same work item; no separate approval document is required.
3. **Recheck:** If the baseline changes before application, reassess the proposal. Material changes to the proposal or its impact require renewed approval.
4. **Apply:** Satisfy approval conditions before applying the affected changes. Update canonical definitions and references, then run the required checks.

Pause only work that depends on the unresolved decision. Silence is not approval.

### Task verification

- Use Gherkin for behavioral checks and additional verification methods where needed, such as load tests for performance requirements.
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
