# Gate decision record

Records a human decision and its exact reviewed candidate/evidence. Required information and outcomes belong to [Human gates](../../methodology/gates.md#prepare-and-record-a-decision). The bounded file route uses `decision`/`decisions` in [shared schemas](../../schemas/records.schema.json); the record itself does not authenticate the reviewer. `gate` may name one gate or a list of overlapping gates for the same operation, boundary and basis, so one reviewer decision can satisfy their combined requirements.
