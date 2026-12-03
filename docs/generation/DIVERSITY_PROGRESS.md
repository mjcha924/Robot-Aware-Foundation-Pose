# Diversity qualification checkpoint

Implementation and analysis tooling are pushed on `feat/data-generation-pipeline-v1` under `mjcha924`. [Overall rationale](DIVERSITY.md) · [Changes](CHANGES.md).

- Eleven distinct OMY captures pass all eleven stages: all nine selected box cells and two cylinder cells. This is partial completion of the selected 18, not a finished cohort.
- Cylinder wide-arc release and pause/reverse transport pass with the object-specific 1 Nm gripper limit. The remaining seven cylinder cells are being qualified in the recovery run.
- The additional native Franka compact/desk trial and matched-state lighting replays remain queued.
- Software: 176 tests run with 7 USD-dependent skips; 47 generation tests pass in Isaac, including those 7 cases. Existing acceptance thresholds are unchanged.
- The interrupted run is retained as evidence; its incomplete transport attempt was repeated in a fresh directory and passed. Retries do not inflate the accepted logical-capture count.
- Canonical 19-sequence delivery, final media review, archive verification and release publication remain pending. Earlier releases remain unchanged.

The new code is committed; pending captures and release work must not be described as completed results. Replace this checkpoint with the final measured release status after qualification.
