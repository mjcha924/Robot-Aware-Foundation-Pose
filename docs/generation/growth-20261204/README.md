# Dataset growth: objects, motion and viewpoints

**December 4, 2026 · 9 newly accepted sequences / 4,039 frames · development/train**

This batch expands the camera pilot beyond its box/compact-motion concentration. Across the December 2 diversity release, December 3 camera release, and this batch, the verified collection now contains **34 sequences / 15,429 frames**. These totals exclude earlier v1 qualification data and all lighting derivatives.

[Data and provenance](DATA.md) · [Full-resolution videos](MEDIA.md) · [Previous camera analysis](../CAMERAS.md)

## Why these cases

| Coverage gap | Selected cases | Purpose |
| --- | --- | --- |
| Object shape × camera | OMY cylinder from left/right oblique and overhead views | Test whether views previously qualified on the box also produce useful cylindrical-object observations. |
| Motion × camera | Wide-arc and pause/reverse profiles away from the reference view | Add direction, orientation, range and timing variation without silently assuming visibility labels survive the camera change. |
| Context × camera | Desk and shelf-backdrop variants | Reduce the concentration of new viewpoints in the workbench appearance. These remain one workstation with static background props; no in-shelf manipulation is claimed. |
| Release visibility | Middle-oblique release cases for box/cylinder and Franka | Check whether the camera that qualified compact OMY box release transfers to other object, motion and robot configurations. Each trial must qualify independently. |
| Second robot | Native Franka wide-arc transport and middle-view release | Extend the compact Franka POC and expose robot-specific camera or physical failures. |

This is a targeted gap-filling batch, not a balanced factorial design. Some cases vary several factors together, so they do not isolate a single causal effect. Existing seeds and conservative parent groups are preserved across related views; additional clips do not imply statistical independence.

![Coverage growth](media/coverage_growth.png)

![Camera and condition coverage](media/camera_condition_coverage.png)

## Qualification results

Ten requested cases produced 10 completed physical captures and 9 accepted sequences. Ten initial invocations failed at simulator bootstrap because the transient worker did not inherit the previously used EULA environment setting; they generated no physical trajectories and are retained separately in the attempt ledger. No acceptance threshold, controller, renderer or calibration rule was changed for this batch.

| Robot / object | Condition | Motion / context | Camera | Result |
| --- | --- | --- | --- | --- |
| omy / cylinder | partial_occlusion | compact / desk | oblique_left | [Accepted: 240 frames](evidence/generation_growth_omy_20261204_11/status.json) |
| omy / cylinder | partial_occlusion | compact / desk | oblique_right | [Accepted: 240 frames](evidence/generation_growth_omy_20261204_12/status.json) |
| omy / cylinder | grasp_transport | wide_arc / desk | overhead | [Accepted: 725 frames](evidence/generation_growth_omy_20261204_13/status.json) |
| omy / cylinder | grasp_transport | wide_arc / desk | oblique_right | [Accepted: 725 frames](evidence/generation_growth_omy_20261204_14/status.json) |
| omy / box | grasp_transport | pause_reverse / shelf_backdrop | oblique_right | [Accepted: 736 frames](evidence/generation_growth_omy_20261204_15/status.json) |
| omy / box | release_retreat | wide_arc / desk | oblique_mid | [Accepted: 334 frames](evidence/generation_growth_omy_20261204_16/status.json) |
| omy / cylinder | release_retreat | compact / desk | oblique_mid | [Accepted: 304 frames](evidence/generation_growth_omy_20261204_17/status.json) |
| omy / box | partial_occlusion | pause_reverse / shelf_backdrop | oblique_left | [Accepted: 240 frames](evidence/generation_growth_omy_20261204_18/status.json) |
| franka_panda / box | grasp_transport | wide_arc / desk | oblique_right | [Rejected: 31.0 s exceeds 30 s clip limit](evidence/generation_growth_franka_20261204_11/status.json) |
| franka_panda / box | release_retreat | compact / desk | oblique_mid | [Accepted: 495 frames](evidence/generation_growth_franka_20261204_12/status.json) |

All accepted samples pass the original eleven stages plus the requested-versus-recorded camera-pose audit. This includes measured task behavior, forward kinematics, controller Jacobians, image/model geometry, technical and scenario acceptance, video checks and final delivery validation. Raw observations and labels are byte-verified during canonical delivery; only sequence identifiers change. Failed captures remain outside the training cohort.

[Validation summary](evidence/validation_summary.json) · [Full attempt ledger](evidence/coverage.json) · [Cumulative coverage](evidence/cumulative_coverage.json) · [Source hashes matched to the committed implementation](evidence/source_parity.json)

## What the data shows

The native Franka wide-arc transport trial passes measured grasp/release, kinematics, calibration and geometry, but its selected interval is 930 frames (31.0 s), exceeding the unchanged 30 s technical limit. It contributes zero accepted frames. [Technical rejection evidence](evidence/generation_growth_franka_20261204_11/sample_validation_acceptance.json). This exposes a protocol/interval-selection limitation for longer recipes; a future duration-aware selection policy must be explicit, retain the required task/recovery evidence, and be requalified. This batch does not trim it silently or relax the limit.

The paired wide-arc cylinder trials illustrate the purpose of crossing motion and camera: the overhead view contains a longest complete occlusion of 2.00 s, while the right-oblique view retains at least 48.2% target visibility. Both satisfy the transport protocol. They are separate physical executions with matched recipe/grouping, not extra independent motion families or an exact matched-state rendering experiment.

![Measured trajectories and visibility](media/measured_paths_visibility.png)

Paths and visibility use recorded states from accepted intervals. Noncontact examples intentionally leave the target almost stationary while the robot moves; release clips include a different interval from transport clips. Simulator jitter contributes to path length. These plots describe generated observations, not tracker accuracy.

The previews below are actual accepted simulator captures at 4 fps. Each storyboard includes the beginning, two intermediate samples, the lowest-visibility frame, and the end (duplicate indices removed). Full videos preserve the original 30 fps timing.

**omy / cylinder · partial_occlusion · compact / desk · oblique_left**

![Preview](media/omy_cylinder_partial_occlusion_00_compact_desk_view_oblique_left.gif)

[Measured-state storyboard](media/omy_cylinder_partial_occlusion_00_compact_desk_view_oblique_left.png) · [RGB video](media/omy_cylinder_partial_occlusion_00_compact_desk_view_oblique_left.mp4) · [Geometry overlay](media/omy_cylinder_partial_occlusion_00_compact_desk_view_oblique_left_geometry.mp4)

**omy / cylinder · partial_occlusion · compact / desk · oblique_right**

![Preview](media/omy_cylinder_partial_occlusion_00_compact_desk_view_oblique_right.gif)

[Measured-state storyboard](media/omy_cylinder_partial_occlusion_00_compact_desk_view_oblique_right.png) · [RGB video](media/omy_cylinder_partial_occlusion_00_compact_desk_view_oblique_right.mp4) · [Geometry overlay](media/omy_cylinder_partial_occlusion_00_compact_desk_view_oblique_right_geometry.mp4)

**omy / cylinder · grasp_transport · wide_arc / desk · overhead**

![Preview](media/omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead.gif)

[Measured-state storyboard](media/omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead.png) · [RGB video](media/omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead.mp4) · [Geometry overlay](media/omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead_geometry.mp4)

**omy / cylinder · grasp_transport · wide_arc / desk · oblique_right**

![Preview](media/omy_cylinder_grasp_transport_00_wide_arc_desk_view_oblique_right.gif)

[Measured-state storyboard](media/omy_cylinder_grasp_transport_00_wide_arc_desk_view_oblique_right.png) · [RGB video](media/omy_cylinder_grasp_transport_00_wide_arc_desk_view_oblique_right.mp4) · [Geometry overlay](media/omy_cylinder_grasp_transport_00_wide_arc_desk_view_oblique_right_geometry.mp4)

**omy / box · grasp_transport · pause_reverse / shelf_backdrop · oblique_right**

![Preview](media/omy_box_grasp_transport_00_pause_reverse_shelf_backdrop_view_oblique_right.gif)

[Measured-state storyboard](media/omy_box_grasp_transport_00_pause_reverse_shelf_backdrop_view_oblique_right.png) · [RGB video](media/omy_box_grasp_transport_00_pause_reverse_shelf_backdrop_view_oblique_right.mp4) · [Geometry overlay](media/omy_box_grasp_transport_00_pause_reverse_shelf_backdrop_view_oblique_right_geometry.mp4)

**omy / box · release_retreat · wide_arc / desk · oblique_mid**

![Preview](media/omy_box_release_retreat_00_wide_arc_desk_view_oblique_mid.gif)

[Measured-state storyboard](media/omy_box_release_retreat_00_wide_arc_desk_view_oblique_mid.png) · [RGB video](media/omy_box_release_retreat_00_wide_arc_desk_view_oblique_mid.mp4) · [Geometry overlay](media/omy_box_release_retreat_00_wide_arc_desk_view_oblique_mid_geometry.mp4)

**omy / cylinder · release_retreat · compact / desk · oblique_mid**

![Preview](media/omy_cylinder_release_retreat_00_compact_desk_view_oblique_mid.gif)

[Measured-state storyboard](media/omy_cylinder_release_retreat_00_compact_desk_view_oblique_mid.png) · [RGB video](media/omy_cylinder_release_retreat_00_compact_desk_view_oblique_mid.mp4) · [Geometry overlay](media/omy_cylinder_release_retreat_00_compact_desk_view_oblique_mid_geometry.mp4)

**omy / box · partial_occlusion · pause_reverse / shelf_backdrop · oblique_left**

![Preview](media/omy_box_partial_occlusion_00_pause_reverse_shelf_backdrop_view_oblique_left.gif)

[Measured-state storyboard](media/omy_box_partial_occlusion_00_pause_reverse_shelf_backdrop_view_oblique_left.png) · [RGB video](media/omy_box_partial_occlusion_00_pause_reverse_shelf_backdrop_view_oblique_left.mp4) · [Geometry overlay](media/omy_box_partial_occlusion_00_pause_reverse_shelf_backdrop_view_oblique_left_geometry.mp4)

**franka_panda / box · release_retreat · compact / desk · oblique_mid**

![Preview](media/franka_panda_box_release_retreat_00_compact_desk_view_oblique_mid.gif)

[Measured-state storyboard](media/franka_panda_box_release_retreat_00_compact_desk_view_oblique_mid.png) · [RGB video](media/franka_panda_box_release_retreat_00_compact_desk_view_oblique_mid.mp4) · [Geometry overlay](media/franka_panda_box_release_retreat_00_compact_desk_view_oblique_mid_geometry.mp4)

## Remaining gaps

The camera/object/condition matrix still contains unqualified cells. View-dependent rejection can bias the accepted subset, and these related development clips are not a held-out test set. Keep robot/object/motion families and their camera/context/lighting siblings together when defining future splits. Lighting is planned but not re-rendered in this batch; the baseline captures and earlier separately audited lighting examples remain distinct. No tracker was trained, no real-world transfer was measured, and support for arbitrary robot arms is not established.

Next expansion should use the measured matrix to choose missing camera/condition cells, then add explicitly qualified lighting derivatives and additional object/robot assets. Empty cells require physical and image qualification rather than relabeling rejected captures.
