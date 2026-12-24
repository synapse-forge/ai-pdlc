---
version: 0.1.0
---

# Working File Layout

This document is the authoritative layout of the per-project
`<project>-aipdlc` folder. It is written for the agents and tools that create
and maintain this folder, and for the humans who review its output. Every path
under this folder is either a **projection** (a regenerable mirror of the
source project) or **workspace** (persistent AI-PDLC state).

## Purpose

This document fixes exactly three things, and nothing else:

1. **File structure** — the exact tree AI-PDLC creates on initialization and
   maintains as work progresses.
2. **Template index** — the reusable templates that can be applied, grouped by
   artifact family, with their actual versions and digests.
3. **Projection vs. workspace** — which parts are a regenerable mirror of the
   source project and which parts are persistent state that must survive a
   mirror rebuild.

## Scope

- Governs **only** the per-project `<project>-aipdlc` folder.
- The lifecycle and version state of individual artifacts is recorded **inside those artifacts**, not in this document. This document fixes the tree, not the per-artifact status machine.

## Conventions

| Rule | Value |
| :--- | :--- |
| Folder name | `<project>-aipdlc`, all lower-case |
| File/folder naming | `dash-case` |
| Structured, versioned data | `.yaml` |
| Human-readable prose | `.md` |
| Work-item IDs | `WI-NNN-<slug>` (NNN = zero-padded 3-digit sequence) |
| Decision IDs | `ADR-NNNN` (zero-padded 4-digit sequence) |
| Root human file | `README.md` is the only mandatory human-readable file |

## Top-level layout

```text
<project>-aipdlc/
├── README.md                         # human-readable authority
├── project.yaml                      # machine-readable project identity
├── projection/                       # REGENERABLE MIRROR of the source project
│   ├── manifest.yaml
│   ├── artifacts.yaml
│   ├── trace-catalog.yaml
│   ├── architecture/
│   │   └── index.md
│   ├── decisions/
│   │   ├── ADR-0001.md
│   │   └── ADR-0002.md
│   ├── planning/
│   │   └── (temporarily empty)
│   ├── project/
│   │   ├── dependencies.md
│   │   ├── inventory.md
│   │   ├── ownership.md
│   │   ├── repo-links.md
│   │   └── system-map.md
│   ├── schemas/
│   │   └── ((temporarily empty))
│   ├── specifications/
│   │   └── index.md
│   └── tests/
│       └── (temporarily empty)
└── workspace/                        # PERSISTENT AI-PDLC state
    ├── context-packs/
    │   ├── distilled/
    │   └── maps/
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
    │   ├── implementation/
    │   ├── release/
    │   └── testing/
    ├── releases/
    │   ├── release-records/
    │   └── rollback-records/
    ├── risks/
    │   └── risk-register.yaml
    ├── retrospectives/
    ├── verification/
    └── work-items/
        └── WI-001-sample-name/
            ├── deltas/
            ├── decisions-gates.yaml
            ├── description.yaml
            ├── report.yaml
            └── state.yaml
```

## Projection vs. workspace

### `projection/` — regenerable mirror

`projection/` is a derived view of the source project's current state. It is
reconstructable from `project.yaml` together with `projection/artifacts.yaml`,
`projection/manifest.yaml`, and `projection/trace-catalog.yaml`.

- It can be **rebuilt** at any time without losing AI-PDLC work.
- It can be **out of date**: when the source digests recorded in
  `projection/manifest.yaml` no longer match the mirrored content, the
  projection is marked stale instead of being silently rewritten. Being stale
  is an explicit, detectable state (drift), not a failure.
- It never holds AI-PDLC's own decisions, traces, risks, or work items.

### `workspace/` — persistent state

`workspace/` is everything AI-PDLC itself produces that must survive a
projection rebuild: work items, traces, decisions, risks, releases,
retrospectives, evaluations, verification evidence, and each pod's working
artifacts.

- It is **not regenerable** from the source project; it is the durable record
  of AI-PDLC's work.
- `workspace/risks/risk-register.yaml` is the single shared risk register that
  every pod reads and writes. It is state, therefore it lives here and not in
  `projection/`.

## Directory & file reference

"Created" is descriptive of how the tree comes into being (`init` = created by
initialization, `first-run` = created on first use, `per-item` = created for
each work item, `mirror` = generated from the source project and rebuildable).
Authoritative lifecycle/version state is recorded inside each artifact, not in
this column.

| Path | Kind | Holds | Created |
| :--- | :--- | :--- | :--- |
| `README.md` | root | Human-readable authority: ownership, generation, lifecycle, and edit rules. The only mandatory human-readable file. | init |
| `project.yaml` | root | Machine-readable project identity, sources, adapters, profiles, adoption stage, and project policies. | init |
| `projection/manifest.yaml` | projection | Source snapshot, hashes, and schema/generator versions. | mirror |
| `projection/artifacts.yaml` | projection | Inventory of raw source artifacts. | mirror |
| `projection/trace-catalog.yaml` | projection | Relations from projection artifacts back to source files. | mirror |
| `projection/architecture/index.md` | projection | Distilled architecture index. | mirror |
| `projection/decisions/ADR-NNNN.md` | projection | Mirrored architecture decision records. | mirror |
| `projection/planning/` | projection | Projected planning surface (empty at init). | mirror |
| `projection/project/dependencies.md` | projection | Distilled dependencies map. | mirror |
| `projection/project/inventory.md` | projection | Distilled project inventory. | mirror |
| `projection/project/ownership.md` | projection | Distilled ownership map. | mirror |
| `projection/project/repo-links.md` | projection | Links to source repositories. | mirror |
| `projection/project/system-map.md` | projection | Distilled system map. | mirror |
| `projection/schemas/` | projection | Projected schemas (empty at init). | mirror |
| `projection/specifications/index.md` | projection | Specification index. | mirror |
| `projection/tests/` | projection | Projected tests (empty at init). | mirror |
| `workspace/context-packs/distilled/` | workspace | Distilled context artifacts (context-budget controlled). | first-run |
| `workspace/context-packs/maps/` | workspace | Context maps. | first-run |
| `workspace/evaluations/benchmarks/` | workspace | Evaluation benchmarks. | first-run |
| `workspace/evaluations/models/` | workspace | Model artifacts and provenance. | first-run |
| `workspace/evaluations/prompts/` | workspace | Pinned prompts. | first-run |
| `workspace/evaluations/reports/` | workspace | Evaluation reports. | first-run |
| `workspace/evaluations/skills/` | workspace | Skill evaluation evidence. | first-run |
| `workspace/planning/initiatives/` | workspace | Initiatives. | first-run |
| `workspace/planning/roadmaps/` | workspace | Roadmaps. | first-run |
| `workspace/pods/<pod>/` | workspace | Working artifacts of one pod (see pod table). | first-run |
| `workspace/releases/release-records/` | workspace | Release records. | first-run |
| `workspace/releases/rollback-records/` | workspace | Rollback records. | first-run |
| `workspace/risks/risk-register.yaml` | workspace | The single shared risk register. | init |
| `workspace/retrospectives/` | workspace | Retrospective artifacts. | first-run |
| `workspace/verification/` | workspace | Verification evidence. | first-run |
| `workspace/work-items/WI-NNN-<slug>/description.yaml` | workspace | Work-item scope, plan, and acceptance criteria. | per-item |
| `workspace/work-items/WI-NNN-<slug>/report.yaml` | workspace | Work-item outcome and evidence. | per-item |
| `workspace/work-items/WI-NNN-<slug>/state.yaml` | workspace | Work-item purpose, risk, status, gates, pins, blockers, escalations, and transition log. | per-item |
| `workspace/work-items/WI-NNN-<slug>/decisions-gates.yaml` | workspace | Gate decisions and recorded sign-off. | per-item |
| `workspace/work-items/WI-NNN-<slug>/deltas/` | workspace | Revision deltas of the change set. | per-item |

## Pod folders

Each pod gets a folder under `workspace/pods/`, created on the pod's first run.
No pod folder is required at initialization. The three folders already
materialized in this instance are the result of those pods having run.

| Pod (DESCRIPTION.md) | Folder under `workspace/pods/` | Typical gate |
| :--- | :--- | :--- |
| Product Strategy | `product-strategy` | PO |
| Requirements / Spec | `requirements` | PO (class confirmed with RO) |
| Architecture | `architecture` | TR |
| UI/UX Design (optional) | `ui-ux-design` | TR |
| Security & Compliance | `security-compliance` | RO or delegated security owner |
| Planning | `planning` | TR |
| Implementation | `implementation` *(present)* | deterministic checks only |
| Testing / QA | `testing` *(present)* | deterministic checks only |
| Orchestration | `orchestration` | TR |
| DevOps / Release | `release` *(present)* | RA |
| Operations / SRE | `operations` | RA |
| Analysis | `analysis` | PO |
| Data / Fine-tuning | `data` | RO |
| Skills / Agents | `skills` | TR |
| Knowledge / Context | `knowledge` | deterministic budget checks only |

> **Versions** are per-template SemVer; `Digest` is the pinned git object hash
> of the template file, filled when the template is materialized. This document
> carries its own independent version in the front matter.