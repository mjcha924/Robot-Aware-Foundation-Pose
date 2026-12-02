# Diversity qualification checkpoint

Implementation and analysis tooling are pushed on `feat/data-generation-pipeline-v1` under `mjcha924`. [Overall rationale](DIVERSITY.md) · [Changes](CHANGES.md).

- Six distinct OMY diversity captures currently pass all eleven stages. This is partial completion of the selected 18, not a finished cohort.
- Corrected cylinder wide-arc release and pause/reverse transport both pass with the object-specific 1 Nm gripper limit. The three box occlusion contexts and compact box transport are also accepted.
- The wider box transport has passed physical grasp/release; image qualification is still in progress. Remaining OMY cells, the additional Franka trial, and new matched-state lighting are queued.
- Software: 176 tests run with 7 USD-dependent skips; 47 generation tests pass in Isaac, including those 7 cases. Existing acceptance thresholds are unchanged.
- Canonical 19-sequence delivery, final media review, archive verification and release publication are pending. Earlier releases remain unchanged.

The new code is committed; pending captures and release work must not be described as completed results. Replace this checkpoint with the final measured release status after qualification.
