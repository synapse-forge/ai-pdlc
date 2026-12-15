# Data / Fine-tuning

Architecture vision; dataset/training executors and output contracts pending.

Owns training/evaluation datasets, model fine-tuning and their provenance. Application data definitions and business rules remain with their specification owners.

- **Input:** authorized capability objective, permitted versioned data, provenance/usage constraints and evaluation criteria.
- **Proposed agent and tools:** a dataset curator identifies suitable evidence and gaps; deterministic data checks, training and evaluation tools execute the declared procedure.
- **Output / consumers:** versioned datasets/models, lineage and evaluation evidence for Skills / Agents and Analysis.
- **Boundary:** a new model is a candidate capability, not an installed default. Data access and applicable RO decisions follow the [Risk Model](../../risk-model/risk-model.md) and [Human gates](../../methodology/gates.md).

Follow the common [handoff rules](../README.md#handoffs). Fine-tuning is not required for documentation conversion.

Application [Data Schema](../../templates/data-schema/README.md) belongs to Requirements, not Data/Fine-tuning. Its structural validation does not implement training or establish migration safety.
