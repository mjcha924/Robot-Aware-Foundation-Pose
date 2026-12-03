# Camera viewpoints: matched-state screen and physical qualification

[Design, rationale and reproduction](../CAMERAS.md) · [Machine-readable screen](preview/report.json)

The camera extension adds overhead and two lower oblique views to the original reference view. The image comparisons below hold the measured robot/object state fixed, so their differences expose viewpoint effects. They are sparse screening renders, **not additional accepted training sequences**. Physical pilot qualification is in progress; its accepted/rejected coverage will be reported separately.

![Matched states across four camera views](matched_states.png)

Each row selects the lowest-visibility sampled **baseline** state and shows that same state from all four cameras. This is a diagnostic comparison, not an estimate of average visibility or difficulty. In particular, the original partial-occlusion motion becomes complete occlusion overhead and nearly clear from the right. Merely re-rendering a trajectory cannot preserve its scenario label automatically. The physical generator recomputes its noncontact sweep relative to the requested camera and retains all existing gates.

| Source episode | Baseline | Overhead | Oblique left | Oblique right |
| --- | ---: | ---: | ---: | ---: |
| OMY A · workbench | 0.185 | 0.000 | 0.733 | 0.912 |
| OMY B · shelf backdrop | 0.002 | 0.000 | 0.684 | 0.606 |
| OMY C · desk | 0.005 | 0.000 | 0.683 | 0.618 |
| Franka B · desk | 0.567 | 0.003 | 0.693 | 0.397 |

Numbers are target visible/amodal area fractions at the selected state. B captures include release; the B row's selected minimum therefore happens during release, not necessarily during carry. The separate per-parent grids show initial, low-visibility, carry/release and final states.

![Camera positions and heights](camera_positions.png)

The sampled screen contains **72 renders from four accepted physical parents and four views**. All baseline masks reproduce the original target masks with IoU 1.0, and the reference camera matrices match their recordings. No sampled target amodal mask touches the image boundary. These checks validate this sparse screen; they do not replace full-sequence exported-model geometry, initialization, or scenario acceptance.

A separate [all-frame target-framing screen](frustum_screen.json) projects the exported target meshes through every recorded state in the original 19-sequence cohort. All target vertices remain inside the image in **33,744 frame/view checks** (8,436 recorded frames × four views), covering both OMY objects and the native Franka box. This CPU calculation checks projection and framing, not robot occlusion, rendered depth agreement, or new physical trajectories.

A targeted fifth candidate, **middle oblique (60° elevation, +20° azimuth)**, addresses the release-view gap exposed by the initial pilot. Its [additional all-frame framing screen](frustum_screen_mid.json) also passes across all 8,436 recorded frames. It is configured in a separate one-case release plan, so the original four-view matrices retain their identities and scope.

Full grids:

- [OMY noncontact occlusion](preview/omy_box_partial_occlusion_00_compact_workbench/comparison.png)
- [OMY grasp/transport](preview/omy_box_grasp_transport_00_compact_shelf_backdrop/comparison.png)
- [OMY release/retreat](preview/omy_box_release_retreat_00_compact_desk/comparison.png)
- [Franka grasp/transport](preview/franka_panda_box_grasp_transport_00_compact_desk/comparison.png)

The initial physical pilot requests OMY box/compact/workbench A/B/C from the three new views, followed by one native Franka compact/desk trial from the right oblique camera. It holds other factors fixed to expose viewpoint-dependent acceptance gaps. It is not full coverage of both objects, every motion, or every context.

Build the figures with `scripts/build_camera_gallery.py --preview outputs/generation_camera_preview_004 --output <fresh-directory>`. The preview itself is reproducible with `scripts/preview_generation_views.py` and the accepted parent paths recorded in `preview/report.json`. [SHA256SUMS](SHA256SUMS) covers the generated assets. Existing released datasets and splits remain unchanged.

To reproduce the original four-view screen after adding other recipes, explicitly select `--viewpoints baseline overhead oblique_left oblique_right` in the preview or frustum-screen command.
