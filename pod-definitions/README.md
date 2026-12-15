# Pod responsibilities

Routing index for the pods in [DESCRIPTION](../DESCRIPTION.md#pods), using the names from [Working File Layout](../methodology/WORKING-FILE-LAYOUT.md#pod-folders). Classify source content by responsibility, not file name or the availability of an executor. A mixed fragment may belong to several groups; uncertain ownership remains a finding.

| Pod ID / instructions | Owns | Execution status |
| --- | --- | --- |
| [product-strategy](product-strategy/README.md) | Business problem, users/value, goals, success measures, product boundaries and strategic constraints. | Project Context, Metric, Idea and Project Risk conversion. |
| [requirements](requirements/README.md) | Required system behavior, functional rules and applicable quality constraints; links to product intent. | Use Case, Scoped Specification, Glossary, Domain Model, Data Schema and User Story/AC conversion. |
| [architecture](architecture/README.md) | Technical decomposition, interfaces and design decisions satisfying requirements. | Vision. |
| [ui-ux-design](ui-ux-design/README.md) | User experience, layouts, navigation, components and design values. | Vision; applicable to products with a UI. |
| [security-compliance](security-compliance/README.md) | Security/compliance analysis and review findings. | Vision. |
| [planning](planning/README.md) | Bounded tasks, dependencies and delivery sequence. | Vision. |
| [implementation](implementation/README.md) | Code/configuration changes against authorized specifications and plans. | Vision. |
| [testing](testing/README.md) | Test suites and verification evidence. | Vision; independent documentation L4 currently uses the separate VerifierAgent. |
| [orchestration](orchestration/README.md) | Dispatch, continuation, correction limits, gates and evidence collection. | Local documentation route only. |
| [release](release/README.md) | Delivery, rollback preparation and release evidence. | Vision. |
| [operations](operations/README.md) | Runtime observations, incidents and authorized mitigations. | Vision. |
| [analysis](analysis/README.md) | Retrospectives, evaluations and improvement proposals from completed work. | Vision; not incoming-document analysis. |
| [data](data/README.md) | Training/evaluation datasets, model fine-tuning and provenance. | Vision; application data requirements stay with Requirements. |
| [skills](skills/README.md) | Versioned skills, tools and agent capabilities with evaluation evidence. | Vision. |
| [knowledge](knowledge/README.md) | Source inventory, bounded retrieval, semantic grouping and context preparation. | Local UTF-8 intake and grouping. |

## Handoffs

Orchestration dispatches Knowledge to index and group sources, then selects the responsible pod. Product Strategy consolidates business context; Requirements uses relevant context and source evidence to specify behavior. Business rules such as eligibility or payment conditions belong to Requirements, even when supplied in a strategy document. A business objective does not by itself authorize a feature.

The order is dependency-driven: Requirements may process an independent use case while unrelated strategy questions remain open. Missing context blocks only work that needs it. Multiple sources may form one artifact, and one source may supply several pods. Unknown ownership or an unavailable package remains visible; do not force it into the Use Case package.

Producers return candidate references, source traces and findings through [CRP](../artifacts/crp/README.md). Orchestration applies [Verification](../methodology/verification.md) and [Human gates](../methodology/gates.md) before dependent use. Corrections return to the producer; independent review does not edit or approve its own candidate. Subsequent pods consume pinned artifacts and evidence under their own input criteria, not another pod's chat history.

Vision entries describe responsibility and proposed agent roles, not callable agents or approved template contracts. Implemented agents and orchestration are in [tooling](../tooling/README.md); instructions stay here. The runtime routes authorized `product-strategy` and `requirements` groups into their packages. Other groups remain recorded as unfinished; creating their README does not enable execution.
