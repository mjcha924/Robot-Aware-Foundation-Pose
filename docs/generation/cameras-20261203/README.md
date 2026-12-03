# Camera viewpoints: matched-state screen and physical qualification

[Design, rationale and reproduction](../CAMERAS.md) · [Machine-readable screen](preview/report.json)

The pipeline now supports five fixed viewpoints: reference, overhead, two lower oblique views, and a targeted middle-angle view for release. The image comparisons below hold the measured robot/object state fixed, so their differences expose viewpoint effects. They are sparse screening renders, **not additional accepted training sequences**. The completed pilot delivers **6 accepted sequences / 2,954 frames** from eleven requested camera/condition cases. [Download data and provenance](DATA.md).

## Physical qualification

A denotes noncontact occlusion, B grasp/transport, and C supported release/retreat. The OMY pilot crosses box/compact/workbench A/B/C with the three added camera views. The native Franka trial uses box/compact/desk from the right-oblique view. A targeted OMY release follow-up uses the middle-oblique view after the three original added views failed release visibility requirements. Every accepted row passes all eleven original stages plus the requested-versus-recorded camera-pose check. Counts exclude the sparse previews and rejected attempts.

| Robot | Condition | Viewpoint | Result | Evidence |
| --- | --- | --- | --- | --- |
| omy | A | overhead | Rejected: full hiding in a partial-only task | [reports](evidence/generation_camera_omy_001__omy_box_partial_occlusion_00_compact_workbench_view_overhead/status.json) |
| omy | A | oblique_left | Accepted; 240 frames | [video](videos/omy_box_partial_occlusion_00_compact_workbench_view_oblique_left.mp4) |
| omy | A | oblique_right | Accepted; 240 frames | [video](videos/omy_box_partial_occlusion_00_compact_workbench_view_oblique_right.mp4) |
| omy | B | overhead | Accepted; 663 frames | [video](videos/omy_box_grasp_transport_00_compact_workbench_view_overhead.mp4) |
| omy | B | oblique_left | Rejected: 11/15 required occluded frames | [reports](evidence/generation_camera_omy_002__omy_box_grasp_transport_00_compact_workbench_view_oblique_left/status.json) |
| omy | B | oblique_right | Accepted; 663 frames | [video](videos/omy_box_grasp_transport_00_compact_workbench_view_oblique_right.mp4) |
| omy | C | overhead | Rejected: initial visibility 31.8% < 40% | [reports](evidence/generation_camera_omy_002__omy_box_release_retreat_00_compact_workbench_view_overhead/status.json) |
| omy | C | oblique_left | Rejected: no qualifying occluded frames | [reports](evidence/generation_camera_omy_002__omy_box_release_retreat_00_compact_workbench_view_oblique_left/status.json) |
| omy | C | oblique_right | Rejected: no qualifying occluded frames | [reports](evidence/generation_camera_omy_002__omy_box_release_retreat_00_compact_workbench_view_oblique_right/status.json) |
| omy | C | oblique_mid | Accepted; 304 frames | [video](videos/omy_box_release_retreat_00_compact_workbench_view_oblique_mid.mp4) |
| franka_panda | B | oblique_right | Accepted; 844 frames | [video](videos/franka_panda_box_grasp_transport_00_compact_desk_view_oblique_right.mp4) |

The ledger contains 12 attempts for these eleven requested cases, including one interrupted left-oblique A attempt that was rerun successfully. The incomplete left-oblique attempt was terminated during geometry validation; it is not a physical failure and does not add an accepted sample. [Full attempt/coverage ledger](results.json).

The overhead A trial has correct noncontact behavior and geometry but hides the target fully for 1.433 seconds, so it fails the existing **partial-only** scenario. The left-oblique B trial passes physics and geometry but has only 11 frames at visible/amodal ≤0.6, below the benchmark's required 15. The overhead C trial fails initialization because visibility is 31.8% throughout its first 30 frames, below 40%. The left/right lower-oblique C trials stay at or above 68.0%/61.8% visibility and have no qualifying occluded frames. These rejections demonstrate the distinction between valid observations and membership in a particular occlusion benchmark. A separate clear-view/full-occlusion protocol would be needed to admit such controls; the original thresholds were not changed.

The targeted middle-angle release capture **passes unchanged gates**: its first 30 frames have 76.3% visibility, its minimum is 44.5%, and it contains 69 occluded frames and 149 clear frames. This supplies a new accepted C viewpoint while retaining the failed candidates in the coverage ledger.

![Baseline and middle-angle release screen](middle_view/omy_box_release_retreat_00_compact_desk/comparison.png)

This additional ten-image screen uses the previously accepted **desk** parent to choose the camera. The new accepted physical follow-up uses **workbench** and has its own video/data in the matrix above. Together with the initial 72 images, there are 82 matched-state screening renders; these remain separate from the six accepted physical sequences.

This pilot is deliberately controlled, not balanced across all objects, motions and contexts when combined with the earlier cohort. View-dependent acceptance gaps can introduce selection bias. The four-view plans support a broader cross-product, but their planned counts are not delivered coverage or evidence of unbiased tracking.

Validation: **183 software tests run (8 USD-dependent skips); all 54 generation tests pass in Isaac**, including those cases. No new tracker was trained or evaluated. [Test logs](evidence/software_tests.log), [Isaac checks](evidence/isaac_tests.log), and [recorded-source parity with published commits](source_parity.json) are retained.

## Matched-state camera analysis

![Matched states across four camera views](matched_states.png)

Each row selects the lowest-visibility sampled **baseline** state and shows that same state from all four cameras. This is a diagnostic comparison, not an estimate of average visibility or difficulty. In particular, the original partial-occlusion motion becomes complete occlusion overhead and nearly clear from the right. Merely re-rendering a trajectory cannot preserve its scenario label automatically. The physical generator recomputes its noncontact sweep relative to the requested camera and retains all existing gates.

| Source episode | Baseline | Overhead | Oblique left | Oblique right |
| --- | ---: | ---: | ---: | ---: |
| OMY A · workbench | 0.185 | 0.000 | 0.733 | 0.912 |
| OMY B · shelf backdrop | 0.002 | 0.000 | 0.684 | 0.606 |
| OMY C · desk | 0.005 | 0.000 | 0.683 | 0.618 |
| Franka B · desk | 0.567 | 0.003 | 0.693 | 0.397 |

Numbers are target visible/amodal area fractions at the selected state. B captures include release; the OMY B row selects a release state, while the Franka B row selects a lift state. The separate per-parent grids show initial, low-visibility, carry/release and final states.

![Initial four-view camera positions and heights](camera_positions.png)

The sampled screen contains **72 renders from four accepted physical parents and four views**. All baseline masks reproduce the original target masks with IoU 1.0, and the reference camera matrices match their recordings. No sampled target amodal mask touches the image boundary. These checks validate this sparse screen; they do not replace full-sequence exported-model geometry, initialization, or scenario acceptance.

A separate [all-frame target-framing screen](frustum_screen.json) projects the exported target meshes through every recorded state in the original 19-sequence cohort. All target vertices remain inside the image in **33,744 frame/view checks** (8,436 recorded frames × four views), covering both OMY objects and the native Franka box. This CPU calculation checks projection and framing, not robot occlusion, rendered depth agreement, or new physical trajectories.

A targeted fifth candidate, **middle oblique (60° elevation, +20° azimuth)**, addresses the release-view gap exposed by the initial pilot. Its [additional all-frame framing screen](frustum_screen_mid.json) also passes across all 8,436 recorded frames. It is configured in a separate one-case release plan, so the original four-view matrices retain their identities and scope.

Full grids:

- [OMY noncontact occlusion](preview/omy_box_partial_occlusion_00_compact_workbench/comparison.png)
- [OMY grasp/transport](preview/omy_box_grasp_transport_00_compact_shelf_backdrop/comparison.png)
- [OMY release/retreat](preview/omy_box_release_retreat_00_compact_desk/comparison.png)
- [Franka grasp/transport](preview/franka_panda_box_grasp_transport_00_compact_desk/comparison.png)

The physical pilot holds other factors fixed to expose viewpoint-dependent acceptance gaps. Its accepted/rejected matrix above is the achieved result; it is not full coverage of both objects, every motion, or every context.

Build the figures and pilot evidence with `scripts/build_camera_gallery.py --preview outputs/generation_camera_preview_004 --run outputs/generation_camera_omy_001 --run outputs/generation_camera_omy_002 --run outputs/generation_camera_franka_001 --run outputs/generation_camera_omy_003 --output <fresh-directory>`. The preview itself is reproducible with `scripts/preview_generation_views.py` and the accepted parent paths recorded in `preview/report.json`. [SHA256SUMS](SHA256SUMS) covers the generated assets. Existing released datasets and splits remain unchanged.

To reproduce the original four-view screen after adding other recipes, explicitly select `--viewpoints baseline overhead oblique_left oblique_right` in the preview or frustum-screen command.
