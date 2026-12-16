---
version: 0.2.5
---

# Working File Layout

This document is the authoritative layout of the per-project
`<project>-aipdlc` folder. It is written for the agents and tools that create
and maintain this folder, and for the humans who review its output. Root files
describe the project; `projection/` holds rebuildable views, and `workspace/`
holds persistent AI-PDLC records.

## Purpose

This document defines paths, when they are created, and which records must
survive a projection rebuild. Package versions and the template index belong
to [Template Rules](../templates/TEMPLATE-RULES.md#template-registry).

## Scope

- Governs **only** the per-project `<project>-aipdlc` folder.
- The lifecycle and version state of individual artifacts is recorded **inside those artifacts**, not in this document. This document fixes the tree, not the per-artifact status machine.

## Conventions

| Rule | Value |
| :--- | :--- |
| Folder name | `<project>-aipdlc`, all lower-case |
| File/folder naming | `dash-case` |
| Structured, versioned data | `.yaml` unless the artifact package specifies another format |
| Human-readable prose | `.md` |
| Work-item IDs | `WI-NNN-<slug>` (NNN = zero-padded 3-digit sequence) |
| Architecture decision IDs | Stable package artifact IDs; preserve existing `ADR-NNNN` identities when supplied |
| Root human file | `README.md` is the only mandatory human-readable file |

The agent runtime retains requests and accepted responses at `workspace/pods/<role>/<work-item>/CRP-NNNN/{request,response}.yaml`; it stores their pins in the work-item report. The same directory retains `model-input.json` (exact measured reasoning input) and `model-output.json` (content-only reasoning return); the accepted agent response pins the latter. These JSON exchange files are execution evidence, not an additional specification store. `verification` here names the existing independent-verifier function, not a new pod. It stores each candidate revision at `workspace/artifacts/<artifact-type>/<artifact-id>-r<revision>.yaml` (package directories are listed in the [template registry](../templates/TEMPLATE-RULES.md#template-registry)), preserving earlier bytes. Source snapshots use `workspace/sources/<source-id>/<sha256>.txt`; binary/unsupported snapshots remain evidence, not parsed input. Temporary application records use work-item `deltas/CRP-*.apply.yaml` and are removed after success; an interrupted application resumes from them. One project writer holds `workspace/.orchestration.lock` during a command. These paths specialize existing folders; they do not create another artifact registry.

## Top-level layout

Create a working directory and any missing parents immediately before its first authorized file write. Directory existence is not evidence that a pod ran, a check passed, or a result was accepted. Initialization creates only the records listed below.

The [local initializer](../tooling/README.md#project-initialization) creates the root README, project identity, local policy/authority records, supplied risk register and first work-item assignment. It validates their contracts and references before destination writes. Source snapshots, processing maps, reports, decisions, candidates, pod folders and projection views are created by their actual execution steps. Initialization does not establish that any source was processed or any gate passed.

```text
<project>-aipdlc/
├── README.md                         # human-readable usage and edit rules
├── project.yaml                      # machine-readable project identity
├── policy.yaml                       # supplied policy, pinned by project.yaml
├── authority.yaml                    # supplied human roles, pinned by project.yaml
├── projection/                       # REBUILDABLE VIEWS of retained inputs
│   ├── manifest.yaml
│   ├── artifacts.yaml
│   ├── trace-catalog.yaml
│   ├── architecture/
│   │   └── index.md
│   ├── decisions/
│   │   └── ADR-NNNN.md
│   ├── planning/
│   ├── project/
│   │   ├── dependencies.md
│   │   ├── inventory.md
│   │   ├── ownership.md
│   │   ├── repo-links.md
│   │   └── system-map.md
│   ├── schemas/
│   ├── specifications/
│   │   ├── index.md
│   │   └── <artifact-type>/
│   └── tests/
└── workspace/                        # PERSISTENT AI-PDLC state
    ├── artifacts/
    │   └── <artifact-type>/<slug>.<format>  # canonical template artifacts
    ├── context-packs/
    │   ├── distilled/
    │   └── maps/
    │       └── source-processing.yaml
    ├── evaluations/
    │   ├── benchmarks/
    │   ├── models/
    │   ├── prompts/
    │   ├── reports/
    │   └── skills/
    ├── planning/
    │   ├── initiatives/
    │   └── roadmaps/
    ├── pods/                         # per-pod folders, created on first run
    │   └── <pod>/
    ├── releases/
    │   ├── release-records/
    │   └── rollback-records/
    ├── risks/
    │   └── risk-register.yaml
    ├── retrospectives/
    ├── sources/                      # immutable copies when needed
    └── work-items/
        └── WI-001-sample-name/
            ├── deltas/
            ├── decisions-gates.yaml
            ├── description.yaml
            └── report.yaml
```

### Creation responsibilities — implemented documentation route

| Step / writer | Files created and purpose |
| --- | --- |
| Initialization / Orchestration via `init_project.py` | Exactly six records: `README.md`, `project.yaml`, `policy.yaml`, `authority.yaml`, `workspace/risks/risk-register.yaml`, and the first work item's `description.yaml`. They establish explicit settings and scope. |
| Intake / Knowledge via `source_intake.py` | `workspace/sources/` retains original bytes; `workspace/context-packs/maps/source-processing.yaml` records identities, fragments, groups and handling. |
| Agent call / assigned agent | `workspace/pods/<role>/<work-item>/CRP-NNNN/` retains the request, measured input, actual model output and accepted response. Do not pre-create results for calls that have not occurred. |
| Conversion / Product Strategy and Requirements | `workspace/artifacts/<package>/` retains every candidate revision for an authorized implemented producer; see the template registry. The work-item `report.yaml` records outputs, findings, checks and unfinished scope. |
| Verification / tools and Verifier | L0-L3 reports go to `workspace/evaluations/reports/`; L4 evidence remains in the verifier exchange. The work-item report references both, without a second evidence store. |
| Human decision / Orchestration records the authorized reviewer's decision | Work-item `decisions-gates.yaml`; create entries only for actual decisions on the specified basis. |
| Specification acceptance / Orchestration | Prepare exact revisions in work-item `deltas/approval-<artifact-id>-r<revision>.yaml`; check and review them before publishing unchanged bytes to canonical artifact folders. Retain staged files as decision evidence and `report.accepted` as the acceptance record. Temporary `CRP-acceptance.apply.yaml` is removed after successful publication. |
| View publication / Orchestration via `trace_catalog.py` | After a completed conversion, build the three projection YAML records, specification index and exact registered-package copies described below. An explicit rebuild can also display retained drafts; neither action grants approval. |

Other paths in the full tree are reserved. The directory reference below assigns their writers and creation events; file contents require a defined contract and executor before use. If either is missing, report that gap instead of inventing fields or creating empty documents, example decisions or results.

An illustrative development skeleton may retain empty folders and `.gitkeep` files for navigation; runtime operations do not create these placeholders or treat them as evidence. Legacy skeleton entries do not change the working layout: `project.md` does not replace `project.yaml`; ADRs use the Architecture Decision package in `workspace/artifacts/architecture-decision/`; any future Markdown decision view is derived, not canonical; `workspace/verification/` is not an evidence destination. L0-L3 reports and L4 exchanges use the locations above. Existing skeletons are not initialized runtime state; this layout does not instruct tools to delete or migrate them automatically.

## Projection vs. workspace

### `projection/` — rebuildable views

Projection views derive from retained source versions, canonical artifacts,
the source processing map, and `project.yaml`. Version the manifest with the
views; it records the input and generator/configuration versions used.
Indexes locate records; they do not replace their content.

- Rebuilding renders existing records; it does not repeat semantic conversion,
  assign new IDs, or make new approval decisions. New interpretations are
  versioned artifact changes governed by checks and gates.
- Source or canonical-input changes make views stale until refreshed.
  Historical pins remain intact. Check required inputs before writing any view;
  missing or changed retained snapshots leave the published files untouched.
- Projection files may mirror canonical documents and decisions, but are never
  their sole authoritative copy. Edit their canonical owners, not generated views.

The current [generator](../tooling/README.md#projection-generation) reads `project.yaml`, the source processing map and every retained canonical revision of the registered template packages. It copies specification bytes unchanged and derives inventories and trace records. It does not choose a latest/accepted revision, repeat reasoning, resolve findings or perform approval. Drafts and historical errors remain visible; use the canonical work-item reports for verification and decision evidence.

The three machine-readable outputs follow `projection_manifest`, `projection_inventory` and `projection_traces` in [Shared schemas](../schemas/README.md). Trace records copy each artifact's links, including invalid draft links; validity remains a package/L3 concern. Forward and reverse lookup use these same records, not another editable relationship registry.

Before consuming views, run `trace_catalog.py <project> --check-projection`: it compares current inputs/rules, canonical inventory and generated bytes. The generator takes the shared project writer lock, checks for manual edits, writes changed views and publishes the manifest last. Each file write is atomic; the whole set is not. An interrupted publication is unusable until freshness passes; retry with the same inputs to finish it. Only obsolete files listed by the previous manifest and matching its hashes may be removed; unrelated files and canonical records are preserved.

### `workspace/` — persistent state

`workspace/` retains canonical artifacts, source evidence, processing records,
work items, decisions, risks, releases, and verification evidence across rebuilds.

- It is **not regenerable** from the source project; it is the durable record
  of AI-PDLC's work.
- Store template artifacts in `workspace/artifacts/<artifact-type>/`, including
  drafts and approved revisions under [version control](workflow.md#version-control).
  If a canonical artifact already has a registered external owner, reference
  that owner rather than creating a second authority. Filenames are locators;
  IDs and revisions come from artifact content and survive moves.
- Preserve source versions at immutable locations or in `workspace/sources/`;
  never overwrite an old snapshot with new content. The source processing map
  retains IDs, locators, handling records, and finding references under
  [Traceability](traceability.md). Derived reverse links are rebuildable.
- `workspace/risks/risk-register.yaml` is the single shared risk register that
  every pod reads and writes. It is state, therefore it lives here and not in
  `projection/`.

## Directory & file reference

`init` means Orchestration's initializer writes the supplied configuration. `mirror` means Orchestration's view generator publishes the corresponding view from retained inputs, creating its parent folders then. Only the documentation views listed above are implemented; other projection paths await their content contracts and generators. Container folders such as `workspace/evaluations/` follow the parent-creation rule and have no separate records.

Other rows name the responsible writer and the event requiring a write. These are storage responsibilities, not approval rules; artifact lifecycle/version state and governing checks/gates still apply.

| Path | Kind | Holds | Writer / creation event |
| :--- | :--- | :--- | :--- |
| `README.md` | root | Usage, generation, lifecycle and edit rules. Effective policy and human authority belong to the pinned records, not this guide. | init |
| `project.yaml` | root | `product`, `adoption_mode`, `policies`, `authority_refs` under the shared schema. Sources, executors and allowed packages belong to work-item assignments. | init |
| `policy.yaml` | root | Local effective policy installed by the initializer and pinned by project.yaml; no inferred approvals or exemptions. | init |
| `authority.yaml` | root | Local named human roles installed by the initializer and pinned by project.yaml. | init |
| `projection/manifest.yaml` | projection | Pinned input versions/digests, schema and generator/configuration versions. | mirror |
| `projection/artifacts.yaml` | projection | Source records and canonical artifact references/statuses, with pins to originals and exact generated copies. | mirror |
| `projection/trace-catalog.yaml` | projection | Canonical artifact links plus separate processing-map coverage proposals and pinned work-item reports; supports lookup without granting verification or approval. | mirror |
| `projection/architecture/index.md` | projection | Distilled architecture index. | mirror |
| `projection/decisions/ADR-NNNN.md` | projection | Mirrored architecture decision records. | mirror |
| `projection/planning/` | projection | Projected planning surface. | mirror |
| `projection/project/dependencies.md` | projection | Distilled dependencies map. | mirror |
| `projection/project/inventory.md` | projection | Distilled project inventory. | mirror |
| `projection/project/ownership.md` | projection | Distilled ownership map. | mirror |
| `projection/project/repo-links.md` | projection | Links to source repositories. | mirror |
| `projection/project/system-map.md` | projection | Distilled system map. | mirror |
| `projection/schemas/` | projection | Projected schemas. | mirror |
| `projection/specifications/index.md` | projection | Specification index. | mirror |
| `projection/specifications/<artifact-type>/` | projection | Rendered or copied canonical specifications; retain their IDs and revisions. | mirror |
| `projection/tests/` | projection | Projected tests. | mirror |
| `workspace/artifacts/<artifact-type>/` | workspace | Canonical template artifacts, including approved definitions; format follows the package. | Producing pod / retaining a candidate revision; implemented routes are listed in the [Template registry](../templates/TEMPLATE-RULES.md#template-registry). |
| `workspace/context-packs/distilled/` | workspace | Distilled context artifacts (context-budget controlled). | Knowledge / retaining prepared context. |
| `workspace/context-packs/maps/` | workspace | Context maps, including the source index and processing records in `source-processing.yaml`; see Traceability. | Knowledge / recording source identities, fragments or processing progress. |
| `workspace/evaluations/benchmarks/` | workspace | Evaluation benchmarks. | Assigned evaluation executor / retaining the benchmark used for an evaluation. |
| `workspace/evaluations/models/` | workspace | Model artifacts and provenance. | Assigned evaluation executor / retaining evaluated model references and provenance. |
| `workspace/evaluations/prompts/` | workspace | Pinned prompts. | Assigned evaluation executor / retaining the evaluated prompt version. |
| `workspace/evaluations/reports/` | workspace | Deterministic L0-L3 reports and other evaluation reports; referenced by the work-item report. | Check or evaluation executor / recording an actual execution result. |
| `workspace/evaluations/skills/` | workspace | Skill evaluation evidence. | Assigned evaluation executor / retaining skill evaluation evidence. |
| `workspace/planning/initiatives/` | workspace | Initiatives. | Planning / retaining an initiative. |
| `workspace/planning/roadmaps/` | workspace | Roadmaps. | Planning / retaining a roadmap. |
| `workspace/pods/<pod>/` | workspace | Working artifacts of one pod (see pod table). | Assigned pod / first write of its working files or exchange. |
| `workspace/releases/release-records/` | workspace | Release records. | Release / recording actual release execution. |
| `workspace/releases/rollback-records/` | workspace | Rollback records. | Release / recording actual rollback execution. |
| `workspace/risks/risk-register.yaml` | workspace | The single shared risk register. | init |
| `workspace/retrospectives/` | workspace | Retrospective artifacts. | Analysis / retaining a retrospective. |
| `workspace/sources/` | workspace | Original source snapshots when no durable immutable external version is available. | Knowledge's intake tool / retaining source bytes. |
| `workspace/work-items/WI-NNN-<slug>/description.yaml` | workspace | Work-item scope, plan, and acceptance criteria. | Orchestration / recording a supplied assignment; initializer creates the first one. |
| `workspace/work-items/WI-NNN-<slug>/report.yaml` | workspace | Work-item outcome, checks, source/target comparison evidence, and findings with resolution references. | Orchestration and assigned agents / recording actual processing or a blocker. |
| `workspace/work-items/WI-NNN-<slug>/decisions-gates.yaml` | workspace | Gate decisions and recorded sign-off. | Authorized decision recorder / retaining an actual human decision under Human gates. |
| `workspace/work-items/WI-NNN-<slug>/deltas/` | workspace | Temporary `CRP-*.apply.yaml` transactions are removed after success. Retain `approval-*.yaml` and content-addressed `basis-*.txt` as exact review/decision evidence; the report records their source and retained pins. | Agent tools / before applying a recoverable multi-file result. |

## Pod folders

Create `workspace/pods/<pod>/` on first use when the pod needs working files
beyond shared artifacts and work-item records. No pod folder is required at
initialization; the table names paths, not implemented or previously run pods.

| Pod (DESCRIPTION.md) | Folder under `workspace/pods/` | Typical gate |
| :--- | :--- | :--- |
| Product Strategy | `product-strategy` | PO |
| Requirements / Spec | `requirements` | PO (class confirmed with RO) |
| Architecture | `architecture` | TR |
| UI/UX Design (optional) | `ui-ux-design` | TR |
| Security & Compliance | `security-compliance` | RO or delegated security owner |
| Planning | `planning` | TR |
| Implementation | `implementation` | deterministic checks only |
| Testing / QA | `testing` | deterministic checks only |
| Orchestration | `orchestration` | TR |
| DevOps / Release | `release` | RA |
| Operations / SRE | `operations` | RA |
| Analysis | `analysis` | PO |
| Data / Fine-tuning | `data` | RO |
| Skills / Agents | `skills` | TR |
| Knowledge / Context | `knowledge` | deterministic budget checks only |

This document's version is independent of package and artifact revisions.

### Optional native decision companions

For packages supporting [Business Logic](../templates/BUSINESS-LOGIC.md), the runtime writes immutable `.dmn` files beside their canonical owner YAML in `workspace/artifacts/<package>/`. The model supplies XML only in its bounded response; the runtime derives file names and SHA-256 digests. Owner YAML references the file, digest and decision ID. Its revision includes those bytes; prior revisions remain resolvable. Approval, recorded Git content and verification cover the companion. `projection/specifications/<package>/` receives verbatim rebuildable copies; editing those views does not update canonical rules.
