# New-data stress test results (OMY + Franka, oracle-first-frame init)

Plan: docs/OMY_NEWDATA_EVAL_PLAN.md (written before any run). Runs: outputs/omy_newdata_001 (24 runs x 102 sequences =
2448 evaluations, 0 missing, 0 retries, no crash). Analysis: `scripts/analyze_newdata.py --output
outputs/omy_newdata_001/analysis`. Tables and diagnostics: docs/results/omy_newdata_001/ (tables.md, difficulty_features.py
/ .json, frame_profile.py). No test16 run. All numbers use oracle-first-frame init (GT pose at frame 0).

This is a stress test, not an adoption decision. OMY-O sequences were used to fit the bias / learned-R tables (TRAIN), so
imm-bias numbers on OMY-O are in-sample for those tables.

## Summary (clip-macro surface error mm; geometry-none = mean over seeds 42/43/44)

| group | family | static | hide-hold | hide-carry | imm-corr | imm-bias-s | imm-bias-sf |
|---|---|---:|---:|---:|---:|---:|---:|
| OMY-L (62) | geometry-none | 17.43 | 9.83 | 9.18 | 6.95 | 7.75 | 7.27 |
| OMY-L (62) | FoundationPose | 14.55 | 11.46 | 9.77 | 8.34 | 6.19 | 5.88 |
| OMY-O (31) | geometry-none | 8.07 | 7.11 | 7.21 | 6.95 | 5.79 | 7.02 |
| OMY-O (31) | FoundationPose | 13.13 | 8.30 | 10.04 | 8.54 | 7.36 | 7.00 |
| Franka (9) | geometry-none | 1.16 | 1.16 | 1.16 | 1.13 | 1.21 | 1.32 |
| Franka (9) | FoundationPose | 2.49 | 2.49 | 2.49 | 2.47 | 2.39 | 2.75 |

OMY and Franka pooled (all 102 sequences), and without the two overhead-camera parents (6 sequences, see cause 1):

| family | policy | all 102 | 96 without overhead | rot deg (102) |
|---|---|---:|---:|---:|
| geometry-none | static | 13.15 | 4.72 | 16.8 |
| geometry-none | hide-hold | 8.24 | 3.35 | 13.3 |
| geometry-none | hide-carry | 7.87 | 2.84 | 14.6 |
| geometry-none | imm-corr | 6.44 | 2.33 | 11.3 |
| geometry-none | imm-bias-s | 6.57 | 2.33 | 12.9 |
| geometry-none | imm-bias-sf | 6.67 | 2.36 | 14.2 |
| FoundationPose | static | 13.05 | 3.57 | 16.9 |
| FoundationPose | hide-hold | 9.71 | 5.82 | 11.1 |
| FoundationPose | hide-carry | 9.21 | 3.67 | 11.1 |
| FoundationPose | imm-corr | 7.88 | 2.11 | 8.1 |
| FoundationPose | imm-bias-s | 6.21 | 2.05 | 6.9 |
| FoundationPose | imm-bias-sf | 5.95 | 2.03 | 6.8 |

- Every filter is much better than static. The filters are close to each other once the overhead parents are removed
  (geometry 2.33-2.36 mm, FoundationPose 2.03-2.11 mm).
- validation16 numbers were about 1.1-1.5 mm (geometry) and 2.8 mm (FoundationPose). The new data is harder mainly because
  of a few parents (below), not uniformly.
- Lighting (OMY, derivative minus parent): geometry static +11.5 mm (side) / +7.2 mm (weak_diffuse); with imm-corr +0.0;
  with imm-bias-sf +0.4 / +0.1 mm. Much of the lighting damage in static is the same failure mode as below (loss that is
  never recovered), and the filters remove most of it. Rotation still gets worse with imm-bias (+2 to +6°).
- hide-hold breaks FoundationPose on OMY-L release_retreat (+11 mm vs static).
- Franka (robot never seen in training): 1-2.5 mm, no failure clip. imm-bias-sf is worse than static on release_retreat
  (+0.50 mm geometry, +1.10 mm FoundationPose), see cause 4.

## Causes, looked at frame by frame

Failure clips (mean > 10 mm or lost in final 50 frames) are concentrated: 2 parents x 3 lightings fail for every model and
every policy (24/24), and 3 more parents account for most of the rest. Per-parent features (difficulty_features.json):
camera-object distance is 1.5-1.8 m for all; the two overhead parents have median object mask area 68-112 px and the object
is more than 85 % hidden in 51 % of frames (all others: 0-31 %).

1. **Grasp happens while the object is hidden (overhead camera).**
   - omy_box_grasp_transport_00_compact_workbench_view_overhead, geometry-none-s42: the gripper covers the box from frame
     about 75 (true visible fraction 0.11), closes at about 125, carries it until about 500 and releases it. The object is
     visible again only after release.
   - hide-carry needs visible frames to set `carried` (CarryEvidence), so it never switches to carrying and holds the
     static pose: 90-129 mm.
   - imm-bias-sf freezes the mode update above h 0.85, so the mode can only change through Markov switching: mu_held goes
     from 0.04 to 0.50 over 375 frames. imm-corr and imm-bias-s also have no visible evidence for HELD. All fail (83-132 mm).
   - The same happens in omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead (157-185 mm during transport).
2. **No recovery after release: the hidden test locks itself.**
   - The probe computes h at the *estimated* pose. After release (frame 550+) the box is fully visible (true visible
     fraction 1.00), but the estimate has been dragged by about 160 mm along with the retreating gripper. At that pose the
     gripper is in front of it, so h = 0.95: the hide rules keep holding and imm-bias keeps a weak update. Static refines,
     but the refiner does not come back from 160 mm.
   - imm-corr recovered in this clip (1.1 mm at the end); the others stayed at 137-172 mm.
3. **Marker roll flip (the "cylinder" is the YCB large marker).**
   - omy_cylinder_release_retreat_00_pause_reverse_workbench: after release the object is fully visible, position error is
     below 1 mm, but the geometry estimate is rotated 173-180° about the marker's long axis for every policy. This is
     16.8 mm surface error (no symmetry is declared for the marker; its shape is nearly but not exactly symmetric, ADD-S
     5.1 mm). FoundationPose (RGB, sees the label) does not flip: 3.8 mm with imm-corr.
   - The same flip is the final state of imm-bias-sf in the overhead cylinder clip (158°), where static ended correct.
   - Metric left unchanged (rotation is primary). This is a limitation of the geometry refiner, not of the filters.
4. **Franka release_retreat with imm-bias-sf: a false "hidden" stops mode learning.**
   - franka_panda_box_release_retreat_00_compact_desk_view_oblique_mid__lighting_side, FoundationPose: the gripper is closed
     from frame 0; true visible fraction is about 0.45, but the probe says h = 0.92-0.97 for frames 30-90, so mode updates
     are frozen and mu_held stays near its prior (about 0.45-0.48) while the object moves. Error 17-25 mm in that window
     (static 3-5 mm), recovered by frame 120.
   - Causes 1, 2 and 4 share one root: the mode / hidden decisions need visual evidence, and h is measured at the
     estimate, so a wrong estimate or an occluded grasp cannot be corrected.

## Not done here

No change to any validation16 conclusion; no refit or retraining on this data; test16 not used.
