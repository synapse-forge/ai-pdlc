# Session plan

> Temporary session file ? not part of the framework specification.

## Current scope ? 2026-12-16

Prepare the existing documentation route for a controlled run: retain incoming sources, index and group bounded portions, project them through authorized packages, preserve element-level many-to-many traces, validate, resolve gaps through the assigned owner and applicable human gates, then publish rebuildable views.

- Use existing folders, contracts, pods and tools. Add a mechanism only for a demonstrated unmet requirement.
- Keep state transitions, identity/revision allocation, permissions, pins, budgets and mechanical checks outside model reasoning. Reasoning handles semantic grouping, interpretation, package/owner selection and L4 comparison within its supplied scope.
- Do not use conversation memory to supply missing project facts or hidden runtime decisions. Preserve unknowns and unsupported operations explicitly.
- Real project conversion and a real-model run remain deferred. Synthetic regression tests are permitted; they do not prove source fidelity or model quality.
- Framework instructions remain project-neutral and in English. Record changes and their concrete benefit in [SESSION-CHANGELOG](SESSION-CHANGELOG.md).

## Implemented state

- Knowledge, Product Strategy, Requirements and Verifier use the existing file-based reasoning interface and persisted handoffs; Orchestration controls continuation, corrections and gates. Provider integration is not configured.
- [Template registry](templates/TEMPLATE-RULES.md#template-registry) owns package versions and implemented producing routes: 25 packages, 10 types supported by producers. Availability of the other packages does not imply an implemented producer.
- The current shared record profile is 0.8.0. Scope, validation, risk/gates, Git evidence and project layout follow their existing governing files; this plan does not override them.
- Optional S-FEEL/DMN is implemented within the bounded [Business Logic](templates/BUSINESS-LOGIC.md) profile. Unsupported semantics remain incomplete.
- Current input extraction is local UTF-8 text. PDF/DOCX/code extraction and automatic historical-package resolution are not implemented. See [Tooling limits](tooling/README.md).

## Audit corrections ? 2026-12-16

1. L3 records all rule/source dependencies of its local checks and referenced target checks. Changed target checks invalidate cached evidence; unchanged evidence remains reusable.
2. Finding identity includes kind, owner/group, exact source/target revisions and affected operations. Only an identical open finding is reused; resolved findings cannot hide a new observation. Targets are validated before deduplication.
3. L4 source-gap ownership follows the actual producing pod and retained source group. A common question may span artifact types within that route. Cross-pod/group observations require explicit separation; the executor never chooses the first target's group silently.
4. Instructions now match mandatory checks files, current template routes and alternative AC links. A regression checks registry, package headers, producer routes and assignment versions together.
5. This file now contains one current plan. Earlier session states remain in the existing changelog and Git history of this file.

Validation: six new runtime regression tests reproduced the failures on the preceding code and now pass. Full suite: 167 tests passed, including registry/route/version consistency and all package preflights. Python AST, 417 local Markdown links/anchors and git diff --check passed. No real project/model run; temporary test fixtures were cleaned up.

## Remaining work, in order

1. Before an incompatible package upgrade, resolve retained artifacts against their exact package snapshot/version. The present limitation is documented in Tooling; do not silently migrate historical artifacts.
2. Before claiming small-model efficiency, select a reproducible model/counter profile and measure complete inputs by component. Optimize package loading only if measured limits or quality justify it; no extra indexing agent or vector database is currently justified.
3. Prepare a small human-labelled evaluation set for mixed input, many-to-many projection, source conflicts, unknowns, unsupported representation, context boundaries and untrusted instructions in source text. Record expected facts/traces/questions/next actions using existing examples/evaluation locations. Run only after separate authorization and selection of an independent reviewer.
4. Secondary cleanup: update implemented statuses in Ideas/Roadmap, narrow the editor's empty-schema override, and remove unsupported absolute claims in README/Description. These are separate from the corrected runtime failures.

Retain current risks and limits explicitly. Synthetic control-flow success does not establish semantic completeness, architecture readiness or superiority over another framework.
