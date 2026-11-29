# Expansion diagnostics — 2026-11-29

User authorized three short diagnostic sequences before reviewing a proposed
90-source-run expansion. No full-cohort generation is authorized by this run.

## Current execution

Branch: feature/omy-tracking-dataset.
Fresh output: outputs/omy_expansion_diagnostics_20261129_001.
The output folder contains run_samples.py, config_snapshot.json, per-object
commands/logs, resource measurements, raw captures and audit/package artifacts.
Existing pilot files and the local untracked user brief are preserved.

Three native objects: gelatin box, large marker (cylinder), banana (asymmetric).
Reuse the fixed pilot camera and physical noncontact sweep. Capture 540 frames,
package frames [300,540), retaining the immediately preceding observed state.
Shorten the sweep cycle to 180 frames, leaving approximately 2.75 seconds at the
clear endpoint. Actual visibility and post-reappearance duration require audit.
Each eight-second clip has 240 RGB-D observations at 30 Hz. Seeds 291100–291102.
These are diagnostic/train samples, not an independent test set. Baseline camera
and trajectory are deliberately shared for initial interface checks; motion
diversity and full-occlusion duration are not established by this configuration.

Run capture and replay sequentially. Audit behavior, all-link FK, geometry,
synchronization, inference truth boundary and existing package acceptance.
Technical acceptance alone does not certify the new full-occlusion/recovery
requirements. Inspect measured visibility before calling a sample fully occluded.
Missing checks or failed captures remain diagnostic and must not enter a release.

## Proposed later cohort

Three objects × five scenarios × six independent source runs = 90.
Scenarios: partial occlusion; stationary full occlusion/reappearance; grasp/carry;
release/retreat; independent object/robot motion. Physical slip feasibility remains
unverified. Do not substitute attached or teleported objects for physical slip.
Fixed camera per run, 30 Hz, at least two seconds following reappearance.
Full occlusion duration strata: 0.2–0.5, 0.5–1, 1–2 seconds, measured from masks.
Prioritize pose, approach, trajectory and speed variation over appearance.

Split target: train 54, validation 18, test 18. Keep all derivatives of each
source together. Allocate 3/1/1 per object/scenario cell, then distribute each
cell's sixth run to obtain exact totals and 18/6/6 per object. Freeze source
assignments before selection; keep diagnostic samples out of final test.

Model inputs remain RGB-D, calibration, measured joints/base pose and preceding
state. Object/link GT, contact and event diagnostics stay privileged. Preserve
asset versions, joint inventory, frame/unit conventions, timestamps and checksums.

## Resource and scheduling basis

Observed GPU: RTX 5080 16 GB, driver 595.99.02. Free disk at start: 168 GB.
Simulator started successfully using the existing isolated Isaac Sim environment.
No driver or environment package changes were made.
At 6–8 seconds/run, 90 runs contain 16,200–21,600 delivered frames. Prior payload
scaling suggests approximately 10–14 GB packaged, excluding raw preroll, audits,
failed attempts and training caches. This is a planning estimate, not measurement.
Confirm capture/replay seconds per frame, per-run startup overhead, bytes and
failure rate from these samples before setting a full-batch schedule or cost.
