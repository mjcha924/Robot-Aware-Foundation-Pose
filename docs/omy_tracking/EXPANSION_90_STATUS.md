# 90-sequence expansion — execution status

User explicitly authorized the full expansion on 2026-11-29. Work remains on
feature/omy-tracking-dataset; prior pilot and diagnostic outputs are preserved.

## Completed

- Three new eight-second diagnostic clips technically passed, including FK,
  geometry, timestamps, truth boundary, joint limits and verified checksums.
- These clips have partial occlusion only, with final >=80% visibility lasting
  3.37–3.47 seconds. They do not qualify the full-occlusion scenario.
- Frozen 90-slot source manifest: configs/omy_tracking/expansion_90_20261129.json.
  Exact split 54/18/18; each object 18/6/6. Source runs are independent slots.
- Packager now permits test split. Existing schema and defaults retained.
- Added explicit contiguous full-occlusion/recovery-window diagnostic.

## Running

Full occlusion qualification: outputs/omy_expansion_90_20261129_001.
qualification_status.json reports measured probes. Probe captures are not accepted
cohort sequences. Capture changes robot tool position along the viewing ray and
yaw; zero target-mask area is required before a full-occlusion claim.

## Remaining before bulk acceptance

- Qualify full occlusion on all three objects with duration strata and >=2 s clear tail.
- Qualify grasp/carry and release under visibility requirements.
- Qualify physically documented independent object motion; slip unverified.
- Extend scenario-specific acceptance without weakening existing technical checks.
- Run all 90 independent sources, retain rejected attempts, package and audit.
- Publish local reader-compatible handoff, checksum verification and resource report.

## Timing

Measured three diagnostic sequences: 300.56 s combined capture/audit/package/video
pipeline, plus final overlays/checksums. 90 at that rate implies 2.50 hours, only
if runtime, lengths and successful-first-attempt rate remain comparable.
Scenario qualification and retries are additional; no completion deadline measured.

## Full-occlusion qualification update

Box probe 03 (viewing-ray fraction 0.16, grasp yaw 45 degrees) achieved
73 consecutive zero-target-mask frames, 2.433 s. Raw capture completed; this is
not yet technical acceptance. Probes 00–02 retained visible pixels.
A new three-object qualification is running in
outputs/omy_expansion_full_qualification_20261129_001, using a 120-frame sweep
cycle and full FK/geometry/package checks. Session runtime handle: 26549.
The shorter cycle targets an allowed full-occlusion duration and preserves a
long final clear window; measure actual intervals after replay.

Autonomous completion objective is active for the full 90-source expansion.
Do not mark completion until all scenarios and source/split/technical checks pass.

## Independent-motion implementation

scripts/render_omy_expansion.py preserves the original pilot capture and adds an
optional world-frame PhysX force pulse for free-object occlusion. It records the
requested force and interval in privileged provenance and the applied frame force
in privileged diagnostics. It never directly sets object pose/velocity. API
signature verified against installed omni.physics.tensors RigidBodyView; syntax
checked. Physical behavior and visibility still need simulation qualification.
This is externally disturbed free-object motion, not physical slipping.
Do not run the original stationary-object task-A behavior gate as acceptance for
this scenario; add an explicit displacement/noncontact/settling check while
retaining all common technical gates. Inference reader must remain unchanged.

## Scenario acceptance implementation

scripts/validate_omy_expansion.py adds explicit recovery-tail, full-occlusion
stratum and scenario/task matching checks. Relative-motion replaces only the
inapplicable stationary-A behavior check with measured >=10 mm displacement,
noncontact robot behavior, <=2 mm/2 degree final settling, no table penetration,
and documented physical force provenance. Common technical checks remain required.
Box full qualification passed all checks: 48 hidden frames (1.6 s), 4.8 s clear tail.
The validator uses the simulator Python environment (system Python lacks numpy).

Next prepared test: outputs/omy_expansion_relative_qualification_20261129_001/run_samples.py.
Run only after session 26549 is confirmed complete to avoid capture/replay overlap.
This test applies a world-X 1 N force request for six frames starting at frame 350;
actual physical movement and acceptance are unverified until it runs. Failures
must remain separate. Existing qualification driver continues cylinder/banana.

## Active queue and measured cylinder limitation

Cylinder technical checks passed but full occlusion lasted only 1/30 s. It fails
the requested full-occlusion stratum and remains diagnostic. Banana qualification
continues in session 26549.

Queue session 30412 runs outputs/omy_expansion_90_20261129_001/run_queue.py. It
verifies the existing coordinator PID identity and waits for it to terminate,
then executes relative-motion qualification and the 18-source partial batch
sequentially. Queue status is queue_status.json; per-stage coordinators have
separate logs. A process exit zero is NOT dataset acceptance: inspect per-run
status and all expansion reports. Failed samples are never promoted automatically.
Partial batch output: outputs/omy_expansion_90_20261129_001/partial_batch_001.
The runner varies initial XY, sweep amplitude, clearance and cycle length across
six source runs/object, with seeds and splits from the frozen 90-slot manifest.
Still needed: retries for failed slots, full-occlusion tuning for marker/banana,
all duration strata, independent manipulation runs and final cohort packaging.

## Qualification completion and manipulation preparation

All three full-qualification captures technically completed. Actual visibility:
box 1.6 s full occlusion; cylinder 0.0333 s; banana no full occlusion (minimum
visible fraction 0.3271). Cylinder/banana remain unqualified for full scenario.
The queue has entered relative_qualification; check its live handle 30412 and
queue_status.json before starting any other GPU process.

scripts/run_omy_expansion_manipulation.py prepares independent B and C source
runs, using separate manifest seeds, preserved release controller, and 120-frame
carry hold. It requires --scenario, --output, and optional --limit (default 1).
No manipulation run has started yet. Expanded common gates permit up to 30 s
because user allows variable lengths; other common numerical gates are unchanged.

Acceptance regression against real samples verifies that box passes [1,2] s,
fails [.2,.5] s, marker/banana fail [1,2], and an undisturbed box cannot pass
relative-motion. Missing required common-check keys now fail closed.

## Independent-motion pass and production queue

Box external-force diagnostic passed expanded acceptance: 70.65 mm displacement,
92.38 degree rotation, no robot contact, final 2 s zero measured drift, 5.13 s
clear tail. Full occlusion occurred for 14 frames (0.467 s). It remains outside
cohort slots; not counted toward the 90. Original stationary-A gate correctly
failed, while the explicit relative-motion behavior gate passed.

Queue 30412 is now executing partial_batch_001 (18 distinct source slots).
Second queue session 12613 waits for the first coordinator's verified PID identity
to end, then runs one box grasp qualification, one independently captured box
release qualification, and 18 independent relative-motion sources. Relative force
magnitude scales with object mass; directions/durations vary. Every run still
requires technical plus scenario acceptance, and failed attempts are retained.
Second status file: queue_second_status.json. No GPU jobs overlap by design.

Added scripts/audit_omy_expansion_cohort.py: checks slot IDs, seeds, splits,
scenario identity, independent parent/source hashes, and accepted reports.
--require-complete fails unless all 90 slots and exact 54/18/18 counts exist.
The first snapshot correctly reports 0/90; diagnostic qualification is excluded.
Final delivery still requires separate media decoding and checksum audits.

## First cohort pass and camera proposals

box_partial_occlusion_00 passed all common and expansion checks (99.14 s pipeline).
CPU proposal tool scripts/propose_omy_occlusion_views.py reads captured robot/link
and object geometry, projects candidate fixed camera views, and estimates coverage.
It is deliberately labeled approximate (vertex dilation and convex target hull),
not acceptance. Marker coarse candidates reach zero approximate uncovered area;
banana coarse best leaves about 10%. Fine search output is banana_camera_proposals_fine.json.
These proposals must be recaptured with unchanged robot waypoint coordinates and
new fixed camera pose, then independently validated. Do not report them as captures.

## Camera qualification queue and final delivery guard

Camera qualification prepared in scripts/qualify_omy_expansion_cameras.py for
three proposals each on marker/banana. It preserves robot waypoints and changes
only the fixed camera. Queue session 55287 waits for second coordinator PID
316971, then runs this qualification. Fine banana screening found zero approximate
uncovered candidates near 78–80 degree elevation; simulation proof is pending.

Finalizer scripts/finalize_omy_expansion.py requires all 90 independent source
slots, reruns scenario/joint acceptance before writing, preserves existing folders,
and includes portable readers plus actual amodal masks and checksums. It was
verified to reject the current incomplete cohort without creating the requested
delivery directory. Media decoding and reader-isolation remain final audit steps.
Production box partial slots 00 and 01 have passed; pipeline remains live.

## Independent delivery audit

Added scripts/audit_omy_expansion_delivery.py. It checks per-modality frame IDs,
30-Hz timestamp continuity, all-frame observed-joint FK against privileged link
poses, authored joint limits, complete RGB and overlay MP4 decoding at 30 Hz,
and reader operation with masks/privileged files blocked at initial/middle/final
frames. First production box slot 00 passed: both videos 240 frames; maximum FK
translation error 6.45e-7 m and rotation 1.08e-4 degrees. Visual inspection of its
RGB frame 75 confirms actual robot partial occlusion in the workstation scene.
This audit is prepared for every final sequence; one sample does not prove cohort
completion. Goal and queued GPU pipeline remain active.

## Live independent audit monitor

Session 10834 runs scripts/watch_omy_expansion_audits.py using simulator Python.
It audits only samples whose batch has recorded terminal success (avoids reading
video files still being written). CPU-only audits run alongside GPU capture.
progress.json is atomically refreshed; per-sample immutable reports are under
delivery_audits/. Initial three production samples pass with no audit failures.
Re-audit final copied delivery independently; these reports are pre-delivery checks.

Expansion capture now supports --occlusion-sweep-y for explicit lateral approach
variation; zero retains the pilot controller path. Future relative-motion runs use
varied lateral offsets. Existing running partial batch remains unchanged; assess
its directional diversity before final selection and recapture slots as necessary.

## Remaining production queues prepared

Session 17385 (fourth queue, PID 324852) waits for camera qualification coordinator
PID 318997, then runs scripts/run_omy_expansion_full_batch.py. It tests cycles
30/60/120 and 35/65/125 for the prescribed duration strata; measured acceptance,
not cycle length, determines success. Marker/banana slots are explicitly skipped
as unqualified if no camera proposal passed. Failed attempts remain retained.

Fifth queue runs run_queue_fifth.py, waits for fourth coordinator, then invokes
independent grasp_transport and release_retreat batches. Manipulation runner now
skips already accepted source slots, including valid qualifications, to prevent
duplicate selection. Each scenario still has six independent sources per object.
All GPU queues remain serial. Durations, occlusion, physical behavior and final
clear windows may require per-slot retries after these first attempts.

## Partial batch complete

First production partial batch completed all 18 independent source runs without
technical/scenario failures. Coordinator session 30412 exited 0. Total wall time
1795.46 seconds (~29.9 minutes), including capture, replay, packaging and videos.
Live independent audit monitor catches up within its 15-second polling interval.
Second queue session 12613 has entered grasp_qualification; inspect its reports
before interpreting process completion as accepted manipulation data.

## First grasp qualification failure and correction

Grasp physical checks passed (bilateral hold, ~45 mm/51 degree carry, stable
relative pose), but the short selected interval [309,684) had visibility only
0.40–0.67 and correctly failed amodal_visibility. No acceptance gate was relaxed.
Raw source has clear observed object masks through frame 240 and a clear retreat.
Future B selection now starts 60 frames before descend and ends after retreat,
covering approach, grasp, carry, placement/release and >=2 s recovery. For this
source the intended interval is [202,910), 23.6 s, within the explicit variable
length allowance. This is a full grasp/transport episode with release for recovery,
not a claim that the object is fully visible while still held. C remains a separate
independent source. Preserve failed short sample; re-audit any new interval.

## Portable delivery verification

The release qualification passed and independent-motion sources are running. The first grasp qualification remains rejected for insufficient clear visibility; subsequent grasp captures include the pre-approach and post-release interval, pending validation. `scripts/audit_omy_expansion_bundle.py` now independently verifies the final copied bundle: exact 90 source identities and 54/18/18 splits, checksum coverage and contents, scenario acceptance, all-frame FK and timestamps, review video decoding, reader isolation, all RGB/depth images, and visible/amodal mask pixel counts. A real 240-frame source confirmed mask-count agreement. This final audit has not yet run against a completed bundle. The finalizer marks only revalidated copied manifests accepted; original attempt manifests are preserved.

## Independent-motion retry

`box_relative_motion_03` failed solely the unchanged physical penetration gate: 5.2906 mm below the tabletop, versus the allowed 5 mm. It is excluded. Queue sixth (session 16593) waits for queue fifth PID 325237 and then captures a fresh `relative_retry_001` attempt with force scaled 0.8 and pulse duration scaled 1.5. The original attempt and original coordinator source are preserved. Retry qualification remains unproven. The other independent-motion variants continue unchanged.

## Asymmetric independent-motion qualification

First banana attempt moved only 1.6595 mm, below the 10 mm independent-motion gate; all other checks passed, including no penetration and final stability. It remains excluded. Queue seventh waits for queue sixth PID 355653, then retries slot `asymmetric_relative_motion_00` in a fresh `asymmetric_relative_retry_001` directory with force scaled 3 (3.6 N world X, six capture-frame pulses). This is an unqualified physics adjustment; successful displacement and all original technical/visibility gates must still pass. No pose or velocity assignment is introduced.

## Independent-motion batch completed

The initial 18-source batch completed in 1806.36 seconds, accepting 11: five box and all six cylinder sequences. One box failed tabletop penetration; all six banana attempts failed the 10 mm displacement requirement (1.66–4.05 mm observed). All attempts are preserved; `relative_batch_001/batch_summary.json` records measured results. Camera qualification is now running. Queue eighth waits for queue seventh PID 368987, checks the stronger-force slot-00 qualification, and only if that passes launches fresh retries for the five remaining banana slots at the same force scale. If qualification fails it exits without launching those retries.

## Full-occlusion camera results and fallback

Cylinder camera candidate 1 passed: 20 consecutive hidden frames (0.6667 s), with 4.1333 s clear at the end. Candidate 0 retained 2.48% visibility and failed. All three banana candidates failed visibility: minima 5.83%, 6.13%, 2.87%, and no clear final interval. None counts as full occlusion. The initial full batch now runs qualified box/cylinder sources, leaving banana slots unqualified. Cylinder timing is scaled from its measured qualification, with clip length extended to retain 90 frames after the sweep; all duration-stratum gates remain mandatory.

Queue ninth (session 94277) waits for queue eighth PID 375480, then runs `screen_omy_rendered_cameras.py` against the preserved banana capture. It renders camera candidates at the occluded pose (frame 360) and final pose (539), retaining zero-pixel occlusion plus at least 95% final visibility. Screening is not temporal qualification. If candidates exist, a fresh `camera_qualification_002` tests up to three full dynamic sequences. Only a passing qualification permits the six pending banana full-occlusion slots in `asymmetric_full_batch_002`. All paths are fresh; failed attempts remain intact.

## Short full-occlusion timing

Box slot 00 with a 30-frame sweep never reached zero visibility (minimum 2.57%, only 11 frames at <=60% visible), so it failed. Slot 01 with a 60-frame sweep passed its medium stratum at 0.5333 seconds fully hidden. Queue tenth waits for queue ninth PID 381297 and retries any still-unaccepted short box slots 00/03 with 45-frame sweeps into a fresh directory. These timings remain unqualified until actual visibility passes; accepted slots are skipped automatically.

## Per-slot full-duration recovery

Box slot 02 passed common technical checks but produced only 0.5667 s full occlusion instead of its 1–2 s stratum. This shows that duration calibration must account for each trajectory variant. `recover_omy_full_durations.py` proposes bounded timing changes from the latest measured visibility, preserves each attempt, skips accepted slots, and requires full revalidation. Queue eleventh waits for queue tenth PID 383590 and performs up to three timing attempts per remaining full-occlusion slot. Missing camera qualification and failures unrelated to timing still require further scene work; the retry limit does not waive completion requirements.

## Full-occlusion preroll

Cylinder slot 00 retained one visible pixel and began occluding before its first 15 delivered frames were clear. Future full-occlusion captures/retries now export from raw frame 270 instead of 300, adding one second of settled preroll while retaining the prior robot state. The existing running batch is unchanged. All RGB/depth, geometry replay, timestamps, labels, and videos use the same expanded interval. This preserves the initial-clear gate rather than relaxing it.

## Recovery-view correction

Cylinder slot 01 reached 0.4 s full occlusion but had no final >=80% visible interval with its shorter lateral sweep. Timing alone cannot fix this. The queued recovery controller now increases the sweep magnitude for attempts with less than two seconds final-clear visibility (minimum 0.12 m, bounded at 0.24 m), preserving the measured amplitude across subsequent retries. It independently adjusts timing only when the hidden duration is outside its stratum. These are proposals requiring fresh physics, geometry, and visibility validation; no gate is lowered.

## Independent manipulation source diversity

Before the manipulation bulk stage starts, B/C starting coordinates are offset differently and release runs receive distinct carry translations/yaws. This avoids separate B/C captures that differ only by seed and delivered interval. The already accepted release qualification is preserved. The cohort audit now also detects identical generation arguments after removing seed/output/no-GIF fields, in addition to shared raw-source hashes. Snapshot 004 found no such duplicates among the current accepted sources.

## First manipulation expansion sample accepted

`grasp_transport_batch_001/box_grasp_transport_00` passed all checks with 708 frames (23.6 s), actual physical grasp/carry, minimum visibility 12.06%, and 2.6 s final-clear recovery. This validates the expanded B interval after the earlier short interval failed visibility. Pipeline wall time was 185.45 s. Initial full batch summary is in `full_batch_001/batch_summary.json`: two accepted box sequences, ten rejected captures, and six banana slots skipped for lack of camera qualification. The planned retries remain necessary.

## Cylinder grasp recovery-window failure

`cylinder_grasp_transport_00` passed every common technical/physical check but ended with only 1.8333 s clear visibility. It is excluded. Future manipulation runs use the expansion renderer with 150 retreat frames rather than 90, adding two seconds of actual simulation/recording after retreat. The running grasp coordinator retains its loaded original commands; subsequent release generation uses the extended setting. Queue twelfth waits for queue eleventh PID 385052 and retries cylinder/banana grasp slots whose only failure is a positive but shorter-than-two-second clear tail. Every retry is a new source capture and must pass all gates. No stale frames are duplicated or timestamps synthesized.

## Duration metadata correction

The initial config mechanically assigned duration-stratum labels to all scenarios, including partial-only sequences. Those non-full-condition labels were not acceptance targets and were misleading. The pre-correction plan is preserved as `generation_plan_before_duration_metadata_correction.json`; the current config sets non-full-condition strata to null. All 90 IDs, seeds, object/scenario assignments, splits, and all stationary-full-occlusion duration targets are unchanged. Final sequence metadata now includes actual measured visibility intervals. Manipulation can produce additional longer hidden intervals (for example 2.333 s in the first cylinder grasp); these must not be represented as satisfying a short controlled-occlusion stratum.

## Early continuation with longer recovery recording

After the first three cylinder grasp attempts failed only their short clear tail (1.833/1.8/1.7 s), the old grasp coordinator was stopped at a subprocess boundary instead of generating more known-short captures. Its in-flight cylinder-03 raw capture was allowed to finish normally and remains preserved, unqualified. `continue_grasp_with_extended_tail.py` (session 9118) starts fresh `grasp_transport_batch_002` with the 150-frame retreat recording, skipping all accepted slots. Queue fifth PID 325237 is temporarily held while this continuation runs; the controller resumes it in `finally`, so release generation and later queues remain serialized with GPU work. The old coordinator PID 395330 was terminated only after its current child completed. No goal pause was requested or applied.

## Extended recovery recording validated

The fresh `grasp_transport_batch_002/cylinder_grasp_transport_00` passed all checks with 773 frames and a 3.8333 s final-clear interval (previous attempt: 1.8333 s). Physical grasp/release checks also passed. Pipeline wall time was 198.78 s. This is measured validation of the two-second recording extension, not an assumption based on command duration. The continuation is running the remaining unaccepted manipulation slots.

## Cylinder grasp retention failure

Cylinder grasp slot 04 lost its grasp during carry: relative translation drift 0.335 m and rotation nearly 180 degrees, with 8.23 mm table penetration and no retreat phase. Its complete 1500-frame raw capture is preserved; its unnecessary geometry replay was stopped and explicitly marked in `qualification_rejection.json`. It is excluded. Queue thirteenth waits for queue twelfth PID 408713 and retries this slot with wrist pitch -10 degrees instead of -25, preserving the rest of its distinct trajectory. Future manipulation coordinators check physical behavior and retreat completion before spending GPU time on geometry replay. The existing running coordinator retains its loaded code, so its failures still need monitoring.

## Mid-generation measured checkpoint

`cost_snapshot_002.json` records 73 measured capture attempts and 72 completed pipeline attempts: 1.322 capture hours (a subset of pipeline time), 2.474 pipeline hours, and 15.52 GB allocated within the main output root after hard-link deduplication. This includes rejected attempts and excludes active/incomplete work and separate diagnostic roots; it is not a final cost or completion estimate. The earlier two-hour estimate was insufficient. At this checkpoint 46 source slots pass acceptance and independent delivery checks. The first three asymmetric grasp variants passed, while additional grasp, release, relative-motion and full-occlusion corrective work remains. The final bundle audit now explicitly checks 16-bit grayscale PNG depth encoding in addition to decoding and value limits.

## Continuation after the Codex session stopped (2026-11-29, Claude Code)

State when taken over: no GPU job running; the cohort audit counted 65/90. The last Codex queue ended with three failed retries (box full-occlusion 00/03, cylinder full-duration recovery, cylinder grasp 04).

Two code faults explained most of those retries; neither was a dataset property:

- `run_omy_expansion_full_batch.py` looked for camera qualification under `root.parent`. Under `full_duration_recovery_001/<attempt>/` that path does not exist, so every cylinder recovery attempt stopped at `unqualified_camera` without capturing. It now uses the cohort output root.
- Exporting from raw frame 270 put 30 `noncontact_preroll` frames into task-A samples. The unchanged task-A phase check requires `noncontact_sweep` only, so every 270-start retry failed `task_behavior`. Instead, the renderer now has `--occlusion-hold-frames` (default 0, original behavior). It holds the robot at the clear pose for N frames inside the sweep phase, and the export stays at frame 300. The phase check is not changed.

### Amendment: near-full occlusion (user decision, 2026-11-29)

The user decided that full occlusion does not need zero target pixels: "almost fully hidden" is enough. Rule fixed before the new captures:

- For `full_occlusion` slots only, a frame counts as hidden when visible/amodal <= 0.05. The duration stratum is measured on that definition.
- If a slot has no 5% pass after at most 3 new attempts, a pass at <= 0.10 may fill it.
- Every other check is unchanged: technical acceptance, the 2 s final clear tail, task-A first/last 15 frames >= 0.8 visible, split and seed integrity.
- The strict zero-pixel reports stay where they are. The near-full reports are new files: `validation/expansion_acceptance_near_full_005.json` and `_010.json`.
- `audit_omy_expansion_cohort.py` takes the best tier per slot (strict > 5% > 10%), and the earliest capture within a tier. It reports `tier_counts`.
- Disclosure: the 0.05/0.10 thresholds were chosen after seeing that the banana camera candidates reached 2.9–6.1% minimum visibility.

Re-scoring existing captures with no new GPU work (`scripts/reevaluate_omy_near_full.py`) filled `box_full_occlusion_02` and `_04` at the 5% tier, for 67/90.

Smoke attempt with the hold fix: `continuation_20261129_smoke/box_full_occlusion_00_attempt_00` passed, including the strict zero-pixel definition (0.37 s hidden; 0.43 s at 5%).

The remaining open slots run serially in `scripts/continue_omy_expansion_20261129.py`, output `outputs/omy_expansion_90_20261129_001/continuation_20261129_001`, with up to 3 attempts per slot:

- full occlusion: box, then cylinder with camera 1, then banana with camera 2. Banana uses a larger clear-side amplitude; amplitude 0.09 left it 58–73% visible.
- banana relative motion: force scale bisected between 1x (moved 1.7 mm) and 3x (moved 123 mm and lost the occlusion).
- box relative motion 03: force scale 0.9 / 0.8 / 0.95 (1x penetrated the table by 5.29 mm).
- cylinder grasp 04 and release 03: alternative carry pitch.

Slots that do not pass stay empty and are reported. Results are recorded below when the run ends.

### Continuation result (`continuation_20261129_001`, exit 0)

**82 / 90 slots accepted. All 82 pass the independent delivery audit.** By tier: strict 77, near-full 5% 5 (`box_full_occlusion_02`/`_04`, `cylinder_full_occlusion_01`/`_03`/`_05`). No slot uses the 10% tier. Splits: train 50, validation 16, test 16. Cohort issues: none.

| scenario | accepted | open |
|---|---|---|
| partial_occlusion | 18/18 | — |
| relative_motion | 18/18 | — |
| release_retreat | 18/18 | — |
| grasp_transport | 17/18 | cylinder 04 |
| full_occlusion | 11/18 | banana 00–05, cylinder 00 |

- **Box full 00/03:** both passed strict on the first attempt with the clear hold. The 270-frame export was the only fault.
- **Cylinder full:** 5 of 6 passed. Slot 00 ([0.2, 0.5] s) produced 5, 16 and 5 hidden frames at 5%. The secant step overshot and attempt 2 repeated attempt 0's cycle. It stays open.
- **Banana full:** 0 of 6. With amplitude 0.20 / rise 0.16, the minimum visible fraction was 6.8–21.9%, worse than the camera-2 qualification (2.9% at amplitude 0.09). The 10% tier failed on duration for slots 02/05 (0.27 and 0.17 s against [1, 2] s).
  - Orchestrator fault: when nothing reached 5%, no parameter changed, so attempts 1–2 repeated attempt 0 (12 identical captures). They are kept as recorded.
- **Banana relative:** force scale 2.0 passed all 6 on the first attempt (17–33 mm motion).
- **Box relative 03:** passed at scale 0.8. Scale 0.9 failed `amodal_visibility`.
- **Cylinder release 03:** passed with carry pitch −15°.
- **Cylinder grasp 04:** carry pitch −18 / −30 / −5° all failed the physical behavior check, as did −25 / −10° earlier. It stays open.
- **Media fix:** `full_batch_001/box_full_occlusion_02`/`_04` had no review/overlay videos, because their strict validator failed before encoding. They were encoded afterwards with the same scripts (`video_amendment.log`, `overlay_amendment.log`). The two delivery reports written before encoding were moved to `delivery_audits_superseded/`, not deleted. Re-audit passed.

Not yet done: `finalize_omy_expansion.py` refuses fewer than 90 slots by design. Packaging 82 needs an explicit decision.

### Delivery (2026-11-30, user decision: package 82)

- `finalize_omy_expansion.py --allow-incomplete` lists the open slots and never fills them. It revalidates each slot at the tier it was accepted at, and refuses to package if the cohort audit reports any issue.
- `audit_omy_expansion_bundle.py` accepts exactly the plan minus the declared open slots.
- Output: `outputs/omy_expansion_delivery_20261130_001` (8.4 GB, 82 sequences, train 50 / validation 16 / test 16). The bundle audit passed: all images decoded, mask counts verified, 122,354 checksummed files. The evidence is in `docs/omy_tracking/expansion_delivery_evidence/`.
- FoundationPose compatibility (6 train clips, upstream weights, registered frame 0): registration error 1.1–1.5 mm on 5 clips and 4.0 mm on the release clip. Tracking error was 1.4–2.5 mm on the partial-occlusion, relative-motion and grasp clips. Upstream tracking lost the full and near-full occlusion clips (75–119 mm). Preview page: `docs/omy_tracking/expansion_preview/index.html`.
