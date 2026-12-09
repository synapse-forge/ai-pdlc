# Roadmap

## Document templates

- **Glossary** — Catalog template for canonical terms, meanings, permitted names, and links to related concepts. *Value:* one shared vocabulary, so terminology stays consistent across every document.
- **Metric** — Catalog template defining what is measured, its calculation, units, periods/cohorts, and referenced inputs. *Value:* goals and success criteria have one measurable owner.
- **Idea** — Catalog template recording a problem, proposed solution, expected value, review status, and open questions, without authorizing implementation. *Value:* proposals are captured and reviewed before becoming work.
- **Risk / Validation** — Catalog template recording a risk or testable assumption, consequences, verification method, evidence, and possible responses. *Value:* validation evidence and risks are structured and linkable to the register.
- **Roadmap / Delivery Plan** — Catalog template for planned outcomes, stages, dependencies, estimates, and references to requirements or ideas. *Value:* delivery plans (including this roadmap) become structured and traceable.
- **Project Context** — Guide/Overview template with six blocks: problem/purpose, users/value, goals/success criteria, product boundaries, key constraints, current work context. *Value:* one consolidated brief so agents understand purpose and boundaries without reading whole documents.
- **System Message and Notification** — Separate catalog templates for immediate in-app feedback versus event-based notifications, each with its own schema. *Value:* distinct contracts so display text and delivered messages are not conflated.
- **User Story + Acceptance Criteria** — Task template embedding observable acceptance conditions with stable IDs linked to canonical requirements. *Value:* the smallest bounded change unit with directly testable completion.
- **Gherkin Tests** — Behavioral check format referencing acceptance-criterion and requirement IDs. *Value:* executable behavior checks that produce completion evidence.
- **Interface Contract** — Templates reusing OpenAPI (HTTP) and AsyncAPI (messaging) instead of a custom format. *Value:* native, machine-checkable interfaces validated against standard contracts.
- **Data Schema** — JSON Schema-based template for concrete structures, field types, required fields, and allowed values, linked to Domain Model and requirements. *Value:* data definitions validated and reused across code and contracts.
- **Domain Model** — Schema for entities, fields, relationships, states, transitions, and invariants, referencing business policies. *Value:* one authorized model of domain structure and behavior.
- **UI Component** — Catalog template for anatomy, properties, variants, states, events, and accessibility behavior. *Value:* reusable UI behavior definitions with shared quality references.
- **UI Layout and Navigation Specification** — Layout model schema and navigation map schema (routes, transitions, back navigation, deep links, state restoration). *Value:* composition and routing defined once and linked to Use Cases and access policies.
- **User Journey and Use Case** — Scenario-family templates for the end-to-end experience and system behavior including alternative and error flows. *Value:* behavior and flows traced to specification requirements.
- **Architecture Specification** — Template/model schema for component responsibilities, relationships, and decisions linked to requirements. *Value:* architecture decisions with requirement traceability.
- **Scoped Specification** — One reusable template and schema (common metadata, responsibility/boundaries, stable-ID requirements and rules, typed blocks, references). *Value:* a single generic contract for policies, calculations, and requirements, replacing many bespoke templates.

## Cross-cutting mechanisms

- **Template library** — Shared metadata, ID scheme, typed references, and readiness checks common to every template. *Value:* uniform, interoperable structure across all document types.
- **Semantic review (L4)** — Procedure for fidelity, purpose/value, clarity, consistency, sufficiency, verifiability, and feasibility review. *Value:* independent meaning-level review before downstream use.
- **Canonical ownership and reference integrity** — Rules for one owner per definition with stable IDs, plus validators for unique IDs and resolvable links (owner index derived from definitions). *Value:* prevents competing duplicates and dangling references.
- **Human Gate** — Four-step workflow for ownership/template-contract changes and conflict resolution. *Value:* controlled decision path for changes outside approved boundaries.
- **Controlled agent changes** — Define permitted write paths/templates and the report structure for validation failures, contradictions, and gaps; extend only via a Human Gate. *Value:* agents write only allowed files and surface gaps instead of guessing.
- **Derived-view generator** — Generate ontologies, reverse links, dependency graphs, and plan visualizations from canonical data. *Value:* views on demand without creating competing, manually-edited definitions.
- **Source processing map and intake/refinement** — Catalog linking source version/fragment to target element, question, deferral, or exclusion, with provenance and owner routing. *Value:* full accounting of source material without leaking raw text into specs.
- **Template selection and source conversion** — Four-step procedure (select, separate responsibilities, preserve coverage, verify) with representation-limitation recording. *Value:* mixed source reliably converted to conforming artifacts without losing meaning.
- **Draft validity and implementation readiness** — Define the project minimum and document minimum, with explicit gaps allowed in drafts. *Value:* clear criteria for when a document is filled and a work slice is ready to implement.
- **Task verification** — Gherkin-based behavior checks with results recorded against requirement/story/code/test versions and story-close criteria. *Value:* verifiable completion and consistent post-change review.

## Coverage still to define

- **Coverage contracts (Data, external interfaces/integrations, quality, i18n/l10n, analysis models)** — Define required content and document forms for the remaining areas, keyed to Domain Model, Data Schema, Interface Contract, and scoped specifications. *Value:* remaining domain surfaces get defined, with gaps explicitly tracked.